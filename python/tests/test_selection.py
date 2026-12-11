import sys
import subprocess
import unittest
import numpy as np
from agg_bias import IOModel, optimize, frontier, select_aggregation_level


def curve(ks, bias):
    return [dict(k=k, rms_bias=b) for k, b in zip(ks, bias)]


class SelectionTests(unittest.TestCase):
    def test_reference_curve_and_scale(self):
        rows = curve(range(2, 7), [10, 6, 3, 2.7, 2.5])
        choice = select_aggregation_level(rows)
        self.assertEqual(choice['k'], 4)
        self.assertAlmostEqual(choice['strength'], 0.43333333333333335)
        self.assertEqual(select_aggregation_level(curve(range(2, 7), np.array([10, 6, 3, 2.7, 2.5])*1e-15))['k'], 4)
        self.assertEqual(select_aggregation_level(curve([2, 3, 8, 10], [10, 5, 3, 2]))['k'], 3)
        self.assertEqual(select_aggregation_level(rows, 'threshold', max_bias=3)['k'], 4)
        self.assertIsNone(select_aggregation_level(rows, 'threshold', max_bias=1)['k'])

    def test_no_elbow_and_invalid_input(self):
        for bias in ([4, 3, 2, 1], [2, 2, 2, 2], [0, 0, 0], [1, 2, 3], [2, 1]):
            self.assertIsNone(select_aggregation_level(curve(range(1, len(bias)+1), bias))['k'])
        for rows in ([], curve([1, 1], [3, 2]), curve([1, 2], [3, np.nan]), curve([0, 2], [3, 1])):
            with self.assertRaises(ValueError):
                select_aggregation_level(rows)
        with self.assertRaises(ValueError):
            select_aggregation_level(curve([1, 2, 3], [5, 2, 1]), 'threshold')
        rows = curve([2, 3, 4, 5], [10, 3, 4, 1])
        self.assertTrue(select_aggregation_level(rows)['nonmonotone'])
        self.assertEqual([r['rms_bias'] for r in select_aggregation_level(rows)['table']], [10, 3, 4, 1])

    def test_closed_labels_fit_and_cached_objective(self):
        m = IOModel([[10,2,1,0],[3,12,2,1],[1,3,8,2],[0,1,2,6]], [20,25,15,10])
        a = optimize(m, 3, starts=[[2,1,3,3]], n_random=0, closed=[[0]])
        b = optimize(m, 3, starts=[[1,2,3,3]], n_random=0, closed=[[0]])
        self.assertAlmostEqual(a['loss'], b['loss'], places=12)
        self.assertLess(a['loss'], 1.4)
        mu = np.array([1.,2,-1,0])
        covariance = np.diag([2.,1,3,1])
        weights = [2,1,3,1]
        fit = optimize(m, 2, mu, covariance, weights=weights)
        self.assertAlmostEqual(fit['loss'], m.expected_bias(fit['group'], mu, covariance, weights), places=13)
        for run in fit['runs']:
            self.assertTrue(np.all(np.diff(run['history']) <= 0))
        rows = frontier(m, [1,2,4], n_random=2)
        choice = select_aggregation_level(rows, 'threshold', max_bias=2)
        self.assertIs(choice['fit'], next(r['fit'] for r in rows if r['k'] == choice['k']))

    def test_plotting_is_optional_at_import(self):
        subprocess.run([sys.executable, '-c',
                        "import sys, agg_bias; assert 'matplotlib' not in sys.modules"], check=True)


class PlotTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        try:
            import matplotlib
        except ImportError:
            raise unittest.SkipTest('optional Matplotlib is not installed')
        matplotlib.use('Agg')

    def tearDown(self):
        import matplotlib.pyplot as plt
        plt.close('all')

    def test_axes_and_raw_data(self):
        import matplotlib.pyplot as plt
        from agg_bias import plot_frontier, plot_search
        rows = curve([2,3,5,8], [10,3,4,1])
        choice = select_aggregation_level(rows)
        _, ax = plt.subplots()
        self.assertIs(plot_frontier(rows, selection=choice, ax=ax), ax)
        np.testing.assert_array_equal(ax.lines[0].get_ydata(), [10,3,4,1])
        gains = plot_frontier(rows, type='gain')
        self.assertLess(gains.collections[0].get_segments()[2][-1][1], 0)
        for data in (curve([2], [0]), curve([1,2,3], [0,0,0])):
            plot_frontier(data, type='gain').figure.canvas.draw()
        fit = dict(runs=[dict(history=[4,1], converged=True), dict(history=[9,4], converged=False)])
        ax = plot_search(fit)
        np.testing.assert_allclose(ax.lines[0].get_ydata(), [2,1])
        self.assertEqual(ax.lines[1].get_marker(), 'o')
        self.assertEqual(ax.lines[3].get_marker(), 'x')
        ax.figure.canvas.draw()


if __name__ == '__main__':
    unittest.main()
