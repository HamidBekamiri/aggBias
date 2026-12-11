import unittest
import numpy as np
from agg_bias import IOModel, make_G, optimize, frontier

class MethodTests(unittest.TestCase):
    def setUp(self):
        self.Z = np.array([[10.,2,1,0],[3,12,2,1],[1,3,8,2],[0,1,2,6]])
        self.f = np.array([20.,25,15,10])
        self.m = IOModel(self.Z,self.f)
        self.g = [1,1,2,2]
    def test_notebook_reference_and_identity(self):
        G = make_G(self.g)
        Za, fa = G.T@self.Z@G, G.T@self.f
        La = np.linalg.inv(np.eye(2)-Za/(Za.sum(axis=1)+fa))
        M = G.T@self.m.L-La@G.T
        mu = np.array([1.,2,-1,0]); S=np.diag([2.,1,3,1])
        expected = np.sum((M@mu)**2)+np.sum((M@S)*M)
        self.assertAlmostEqual(self.m.expected_bias(self.g,mu,S),expected,places=13)
        np.testing.assert_allclose(self.m.bias_matrix([1,2,3,4]),0,atol=1e-14)
        np.testing.assert_allclose(self.m.aggregate(self.g).x,G.T@self.m.x)
        shock=np.array([[1.,2,-1,0]])
        self.assertAlmostEqual(self.m.expected_bias(self.g,mu,np.zeros((4,4))),np.sum((M@mu)**2))
        self.assertTrue(np.isnan(self.m.bias_share(self.g,np.zeros((1,4)))[0]))
        # Shared deterministic regression fixture used by R tests.
        self.assertAlmostEqual(expected,0.057755803080969614,places=12)
    def test_search_and_constraints(self):
        fit=optimize(self.m,2,n_random=4,seed=8,closed=[[0]],must_link=[[1,2]])
        self.assertNotEqual(fit['group'][0],fit['group'][1])
        self.assertEqual(fit['group'][1],fit['group'][2])
        for run in fit['runs']:
            self.assertTrue(np.all(np.diff(run['history'])<=0))
            self.assertEqual(len(set(run['group'])),2)
        a=optimize(self.m,2,seed=7,cannot_link=[[0,1]])
        b=optimize(self.m,2,seed=7,cannot_link=[[0,1]])
        np.testing.assert_array_equal(a['group'],b['group'])
        self.assertNotEqual(a['group'][0],a['group'][1])
        self.assertEqual(len(frontier(self.m,[1,2,4],n_random=2)),3)
    def test_invalid(self):
        with self.assertRaises(ValueError): IOModel(np.zeros((2,2)),[0,1])
        with self.assertRaises(ValueError): self.m.expected_bias(self.g,covariance=-np.eye(4))
        with self.assertRaises(ValueError): optimize(self.m,2,must_link=[[0,1],[1,2]])
        with self.assertRaises(ValueError): optimize(self.m,2,starts=[[1,1,1,1]],n_random=0)

if __name__ == '__main__': unittest.main()
