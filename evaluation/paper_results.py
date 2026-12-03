"""Q-errors reported in Kipf et al., "Learned Cardinalities" (CIDR 2019), arXiv:1809.00677.

Columns: median, 90th, 95th, 99th, max, mean.
The scale workload has no table in the paper (only Figure 5), so it is not listed here.
"""
COLUMNS = ["median", "p90", "p95", "p99", "max", "mean"]

PAPER = {
    "synthetic": {  # Table 2
        "PostgreSQL": [1.69, 9.57, 23.9, 465, 373901, 154],
        "Random Samp.": [1.89, 19.2, 53.4, 587, 272501, 125],
        "IB Join Samp.": [1.09, 9.93, 33.2, 295, 272514, 118],
        "MSCN": [1.18, 3.32, 6.84, 30.51, 1322, 2.89],
    },
    "job-light": {  # Table 4
        "PostgreSQL": [7.93, 164, 1104, 2912, 3477, 174],
        "Random Samp.": [11.5, 198, 4073, 22748, 23992, 1046],
        "IB Join Samp.": [1.59, 150, 3198, 14309, 15775, 590],
        "MSCN": [3.82, 78.4, 362, 927, 1110, 57.9],
    },
}
