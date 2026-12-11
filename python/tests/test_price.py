import itertools
import unittest
import numpy as np
from agg_bias import IOModel, PriceModel, make_G, optimize, frontier, select_aggregation_level


class PriceTests(unittest.TestCase):
    def setUp(self):
        self.Z = np.array([[10.,2,1,0],[3,12,2,1],[1,3,8,2],[0,1,2,6]])
        self.f = np.array([20.,25,15,10])
        self.p = PriceModel(self.Z, self.f)
        self.group = [1,1,2,2]

    def test_equations_and_shared_fixture(self):
        p = self.p
        G = make_G(self.group)
        X = G.T @ p.x
        W = (G.T * p.x) / X[:, None]
        La = np.linalg.inv(np.eye(2) - (G.T @ self.Z @ G) / X)
        mu = np.array([.01,.02,-.01,0])
        S = np.diag([.0002,.0001,.0003,.0001])
        detailed_prices = np.linalg.solve(np.eye(4) - p.A.T, mu)
        coarse_prices = np.linalg.solve(np.eye(2) - ((G.T @ self.Z @ G)/X).T, W @ mu)
        np.testing.assert_allclose(p.price_response(mu), detailed_prices)
        np.testing.assert_allclose(p.price_response(mu, self.group), W @ detailed_prices)
        np.testing.assert_allclose(p.price_response(mu, self.group, aggregated=True), coarse_prices)
        money_error = X * (W @ detailed_prices - coarse_prices)
        np.testing.assert_allclose(p.bias_matrix(self.group) @ mu, money_error, atol=1e-14)
        self.assertAlmostEqual(p.expected_bias(self.group, mu, S), 0.0037079229653450094, places=14)
        # A finite set of scenarios with exactly the specified mean/covariance.
        deviations = np.sqrt(4) * np.diag(np.sqrt(np.diag(S)))
        shocks = mu + np.vstack((deviations, -deviations))
        errors = p.price_response(shocks, self.group, monetary=True) - p.price_response(
            shocks, self.group, aggregated=True, monetary=True)
        self.assertAlmostEqual(np.mean(np.sum(errors**2, axis=1)), p.expected_bias(self.group, mu, S), places=14)
        self.assertAlmostEqual(np.mean(np.sum(errors**2 * [2,3], axis=1)),
                               p.expected_bias(self.group, mu, S, weights=[2,1,3,1]), places=14)
        np.testing.assert_allclose(p.bias_share(self.group, shocks),
                                   np.abs(errors).sum(1) / np.abs(p.price_response(shocks, self.group, monetary=True)).sum(1))
        # Final-demand-weighted price changes are aggregation invariant.
        self.assertAlmostEqual(self.f @ detailed_prices, p.aggregate(self.group).f @ coarse_prices, places=13)
        self.assertAlmostEqual(self.f @ detailed_prices, p.x @ mu, places=13)
        np.testing.assert_allclose(W.sum(1), 1)

    def test_level_cost_equivalence_identity_and_units(self):
        p = self.p
        G = make_G(self.group)
        a = p.aggregate(self.group)
        H = np.linalg.inv(np.eye(4) - self.Z / p.x[:, None])
        Ha = np.linalg.inv(np.eye(2) - a.Z / a.x[:, None])
        np.testing.assert_allclose(p.bias_matrix(self.group) / p.x,
                                   G.T @ H.T - Ha.T @ G.T, atol=1e-14)
        np.testing.assert_allclose(p.bias_matrix(range(1,5)), 0, atol=1e-13)
        self.assertTrue(np.isnan(p.bias_share(self.group, np.zeros((1,4)))[0]))
        self.assertIsInstance(a, PriceModel)
        self.assertEqual(a.shock_sd, p.shock_sd)
        self.assertAlmostEqual(p.expected_bias(self.group), p.expected_bias(self.group, covariance=np.eye(4)*.0001))
        self.assertAlmostEqual(PriceModel(self.Z,self.f,shock_sd=.02).expected_bias(self.group),
                               4*p.expected_bias(self.group))
        larger = PriceModel(self.Z*100, self.f*100)
        shock = np.array([.01,.02,-.01,0])
        np.testing.assert_allclose(larger.price_response(shock), p.price_response(shock))
        self.assertAlmostEqual(larger.expected_bias(self.group), 10000*p.expected_bias(self.group), places=10)
        self.assertAlmostEqual(p.expected_bias(self.group, shock, np.zeros((4,4))),
                               np.sum((p.bias_matrix(self.group) @ shock)**2))

    def test_search_directions_constraints_and_selection(self):
        starts = [[1]+list(t) for t in itertools.product((1,2),repeat=3) if 2 in t]
        quantity = IOModel(self.Z,self.f)
        q = optimize(quantity,2,starts=starts,n_random=0)
        p = optimize(self.p,2,starts=starts,n_random=0)
        self.assertAlmostEqual(p['loss'], min(self.p.expected_bias(s) for s in starts), places=13)
        self.assertFalse(np.array_equal(q['group'][:,None] == q['group'], p['group'][:,None] == p['group']))
        constrained = optimize(self.p,2,closed=[[0]],must_link=[[1,2]],cannot_link=[[0,3]])
        self.assertEqual(constrained['group'][1],constrained['group'][2])
        self.assertEqual(np.sum(constrained['group']==constrained['group'][0]),1)
        for run in constrained['runs']:
            self.assertTrue(np.all(np.diff(run['history']) <= 0))
        rows = frontier(self.p,range(1,5),n_random=10)
        choice = select_aggregation_level(rows)
        self.assertEqual(choice['k'],2)
        self.assertEqual(choice['fit']['model_type'],'price')
        self.assertEqual(select_aggregation_level(rows,'threshold',max_bias=.03)['k'],2)

    def test_invalid(self):
        with self.assertRaises(ValueError):
            PriceModel(self.Z,self.f,shock_sd=-.01)
        with self.assertRaises(ValueError):
            self.p.price_response(np.zeros(3))
        with self.assertRaises(ValueError):
            self.p.price_response(np.zeros(4),aggregated=True)
        with self.assertRaises(ValueError):
            self.p.expected_bias(self.group,covariance=-np.eye(4))
        with self.assertRaises(ValueError):
            self.p.aggregate([1,1])


if __name__ == '__main__':
    unittest.main()
