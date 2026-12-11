"""Compare quantity and price aggregation on the supplied 71-industry US table."""
import argparse
import csv
import hashlib
import json
from pathlib import Path
import time

import numpy as np
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

from agg_bias import (PriceModel, make_G, frontier, select_aggregation_level,
                      plot_frontier, plot_search, __version__)
from python_us import load_us_data, write_csv


def main(argv=None):
    root = Path(__file__).resolve().parents[1]
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--data", type=Path, default=root / "data/US_IO_2025_71.csv")
    parser.add_argument("--out", type=Path, default=root / "examples/python_price_us_output")
    parser.add_argument("--ks", nargs="+", type=int, default=list(range(2, 13)))
    parser.add_argument("--n-random", type=int, default=10)
    parser.add_argument("--max-pass", type=int, default=20)
    parser.add_argument("--seed", type=int, default=123)
    parser.add_argument("--shock-sd", type=float, default=.01)
    args = parser.parse_args(argv)
    started = time.perf_counter()
    codes, names, quantity, _, _ = load_us_data(args.data)
    if any(k < 2 or k >= quantity.n for k in args.ks) or args.n_random < 1:
        parser.error("this example needs 2 <= K < industry count and n-random >= 1")
    price = PriceModel(quantity.Z, quantity.f, shock_sd=args.shock_sd)
    settings = dict(n_random=args.n_random, max_pass=args.max_pass, seed=args.seed)
    args.out.mkdir(parents=True, exist_ok=True)
    frontiers = {}
    choices = {}
    for model in (quantity, price):
        results = []
        for k in sorted(set(args.ks)):
            row = frontier(model, [k], **settings)[0]
            row['best_so_far'] = min([r['rms_bias'] for r in results] + [row['rms_bias']])
            previous = results[-1]['rms_bias'] if results else None
            row['marginal_gain_pct'] = (np.nan if previous is None or previous == 0 else
                                        100*(previous-row['rms_bias'])/previous)
            results.append(row)
            converged = sum(run['converged'] for run in row['fit']['runs'])
            print(f"{model.model_type:8} K={k:2}: RMS={row['rms_bias']:.6g}; "
                  f"converged={converged}/{args.n_random}", flush=True)
        frontiers[model.model_type] = results
        choices[model.model_type] = select_aggregation_level(results)
        fields = ['k','rms_bias','best_so_far','marginal_gain_pct','elbow_score']
        write_csv(args.out/f'{model.model_type}_frontier.csv',fields,
                  [{field: row[field] if np.isfinite(row[field]) else '' for field in fields}
                   for row in choices[model.model_type]['table']])

    selected_k = choices['price']['k']
    comparison_k = selected_k if selected_k is not None else frontiers['price'][-1]['k']
    fit_role = 'selected price elbow' if selected_k is not None else 'largest-tested-K illustration; no price elbow selected'
    fits = {kind: next(r['fit'] for r in rows if r['k'] == comparison_k)
            for kind, rows in frontiers.items()}
    cross = []
    for kind, fit in fits.items():
        group = fit['group']
        cross.append(dict(grouping=kind, k=comparison_k,
                          quantity_rms=float(np.sqrt(quantity.expected_bias(group))),
                          price_rms=float(np.sqrt(price.expected_bias(group)))))
        write_csv(args.out/f'{kind}_groups.csv',['code','industry','group'],
                  [dict(code=c,industry=n,group=int(g)) for c,n,g in zip(codes,names,group)])
    write_csv(args.out/'cross_evaluation.csv',['grouping','k','quantity_rms','price_rms'],cross)
    group = fits['price']['group']
    aggregate = price.aggregate(group)
    labels = [f'group_{j}' for j in range(1,aggregate.n+1)]
    write_csv(args.out/'aggregate_transactions.csv',['supplier']+labels,
              [dict(supplier=label,**dict(zip(labels,row))) for label,row in zip(labels,aggregate.Z)])
    write_csv(args.out/'aggregate_final_demand.csv',['group','final_demand','baseline_output'],
              [dict(group=j+1,final_demand=f,baseline_output=x)
               for j,(f,x) in enumerate(zip(aggregate.f,aggregate.x))])

    # Illustrative deterministic cost shock, separate from the distribution
    # used to choose groups. A 0.01 input is one percentage point of unit cost.
    shock_index = codes.index('22') if '22' in codes else 0
    shock = np.zeros(price.n)
    shock[shock_index] = .01
    fine = price.price_response(shock,group)
    coarse = price.price_response(shock,group,aggregated=True)
    money_error = aggregate.x*(fine-coarse)
    share = float(price.bias_share(group,shock[None,:])[0])
    write_csv(args.out/'illustrative_cost_shock.csv',['code','industry','unit_cost_change'],
              [dict(code=c,industry=n,unit_cost_change=float(v)) for c,n,v in zip(codes,names,shock)])
    write_csv(args.out/'price_responses.csv',
              ['group','detailed_price_change','coarse_price_change','detailed_pct','coarse_pct','monetary_error'],
              [dict(group=j+1,detailed_price_change=t,coarse_price_change=a,
                    detailed_pct=100*t,coarse_pct=100*a,monetary_error=e)
               for j,(t,a,e) in enumerate(zip(fine,coarse,money_error))])
    detailed_index = float(quantity.f @ price.price_response(shock) / quantity.f.sum())
    coarse_index = float(aggregate.f @ coarse / aggregate.f.sum())
    np.testing.assert_allclose(detailed_index,coarse_index,rtol=1e-11,atol=1e-13)
    np.testing.assert_allclose(money_error,price.bias_matrix(group)@shock,rtol=1e-10,atol=1e-10)
    np.testing.assert_allclose(aggregate.x,make_G(group).T@price.x,rtol=1e-12)
    zero = price.expected_bias(group,mu=shock,covariance=np.zeros((price.n,price.n)))
    np.testing.assert_allclose(zero,np.sum(money_error**2),rtol=1e-10,atol=1e-12)

    pairs = np.triu_indices(price.n,k=1)
    qg, pg = fits['quantity']['group'], fits['price']['group']
    disagreement = float(np.mean((qg[pairs[0]]==qg[pairs[1]]) != (pg[pairs[0]]==pg[pairs[1]])))
    summary = dict(package_version=__version__,industries=price.n,
                   data_sha256=hashlib.sha256(args.data.read_bytes()).hexdigest(),
                   ks=sorted(set(args.ks)),search_settings=settings,
                   price_shocks=dict(mean=0,covariance='shock_sd^2 * identity',shock_sd=args.shock_sd,
                                     units='primary-input cost change per unit of output'),
                   quantity_shocks=dict(mean=0,covariance='diag(final_demand^2)',units='billion USD'),
                   quantity_selected_k=choices['quantity']['k'],price_selected_k=selected_k,
                   price_selection_reason=choices['price']['reason'],comparison_k=comparison_k,
                   comparison_role=fit_role,cross_evaluation=cross,
                   pairwise_grouping_disagreement=disagreement,
                   price_frontier_nonmonotone=choices['price']['nonmonotone'],
                   quantity_frontier_nonmonotone=choices['quantity']['nonmonotone'],
                   illustrative_shock_industry=codes[shock_index],illustrative_unit_cost_change=.01,
                   illustrative_monetary_bias_share_pct=100*share,
                   final_demand_price_index_change_pct=100*detailed_index,
                   aggregate_price_index_difference=coarse_index-detailed_index,
                   elapsed_seconds=time.perf_counter()-started)
    (args.out/'summary.json').write_text(json.dumps(summary,indent=2,allow_nan=False)+'\n')
    write_csv(args.out/'search_runs.csv',['model','k','start','loss','converged','passes'],
              [dict(model=kind,k=row['k'],start=j+1,loss=run['loss'],converged=run['converged'],passes=run['passes'])
               for kind,rows in frontiers.items() for row in rows for j,run in enumerate(row['fit']['runs'])])

    fig,axes = plt.subplots(2,3,figsize=(18,10),constrained_layout=True)
    plot_frontier(frontiers['quantity'],selection=choices['quantity'],ax=axes[0,0])
    axes[0,0].set(title='Quantity frontier: final-demand shocks',ylabel='RMS output bias (billion USD)')
    plot_frontier(frontiers['price'],selection=choices['price'],ax=axes[0,1])
    axes[0,1].set_ylabel('RMS monetary price-response bias (billion USD)')
    plot_frontier(frontiers['price'],type='gain',selection=choices['price'],ax=axes[0,2])
    axes[0,2].set_title('Price frontier: marginal gains')
    plot_search(fits['price'],ax=axes[1,0],legend=False)
    raw = np.array([[row['quantity_rms'],row['price_rms']] for row in cross])
    normalized = np.divide(raw,raw[0],out=np.full_like(raw,np.nan),where=raw[0]!=0)
    image = axes[1,1].imshow(normalized,cmap='Blues',aspect='auto',vmin=0)
    axes[1,1].set(title=f'Cross-evaluation at K={comparison_k}',
                  xticks=[0,1],xticklabels=['Quantity objective','Price objective'],
                  yticks=[0,1],yticklabels=['Quantity grouping','Price grouping'])
    for i in range(2):
        for j in range(2):
            label = f'{normalized[i,j]:.3f}' if np.isfinite(normalized[i,j]) else 'undefined'
            axes[1,1].text(j,i,label,ha='center',va='center',
                          color='white' if normalized[i,j]>.65*np.nanmax(normalized) else 'black')
    fig.colorbar(image,ax=axes[1,1],label='RMS relative to quantity grouping in each objective')
    positions = np.arange(aggregate.n)+1
    axes[1,2].bar(positions-.18,100*fine,width=.36,label='Detailed prices, output-weighted')
    axes[1,2].bar(positions+.18,100*coarse,width=.36,label='Coarse-model prices')
    axes[1,2].set(title=f'1% unit-cost increase: {codes[shock_index]}',xlabel='Group',ylabel='Price change (%)',xticks=positions)
    axes[1,2].legend(fontsize=8)
    fig.suptitle(f'Supplied US data: {price.n} industries | {fit_role} K={comparison_k}')
    fig.savefig(args.out/'diagnostics.png',dpi=140)
    fig.savefig(args.out/'diagnostics.pdf')
    plt.close(fig)
    print(json.dumps(summary,indent=2),flush=True)
    print(f'Saved price-model comparison in {args.out}',flush=True)


if __name__ == '__main__':
    main()
