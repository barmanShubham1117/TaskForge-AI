from services.evaluation.workload_distribution import WorkloadDistributionScorer


def test_equal_distribution_std_dev_zero():
    result = WorkloadDistributionScorer().score({"emp-1": 5, "emp-2": 5})

    assert result.score == 0.0
    assert result.std_dev == 0.0
    assert result.mean_points == 5.0


def test_single_employee():
    result = WorkloadDistributionScorer().score({"emp-1": 8})

    assert result.score == 0.0
    assert result.mean_points == 8.0


def test_high_imbalance_high_std_dev():
    result = WorkloadDistributionScorer().score({"emp-1": 0, "emp-2": 10})

    assert result.score == 5.0
    assert result.std_dev == 5.0


def test_empty_employee_map():
    result = WorkloadDistributionScorer().score({})

    assert result.score == 0.0
    assert result.mean_points == 0.0
    assert result.per_employee_points == {}


def test_population_std_dev_used():
    result = WorkloadDistributionScorer().score({"emp-1": 2, "emp-2": 4, "emp-3": 4, "emp-4": 4, "emp-5": 5, "emp-6": 5, "emp-7": 7, "emp-8": 9})

    assert round(result.std_dev, 3) == 2.0
