from scipy.optimize import fsolve
def irrFind(cashFlowVec, cashFlowPeriod, compoundPeriod):
    compoundPeriodPerYear = 12.0 / compoundPeriod
    periodRatio = cashFlowPeriod / compoundPeriod
    func = lambda r: sum([cf / (1 + r / compoundPeriodPerYear) ** (i * periodRatio) for i, cf in enumerate(cashFlowVec)])
    irr = fsolve(func, 0.0)
    return irr[0]