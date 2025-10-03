# import os
# import csv


# def load_csv(directory, file_name):
#     file_path = os.path.join(directory, file_name)
#     data = []
#     with open(file_path, mode="r", newline="") as file:
#         reader = csv.reader(file)
#         for row in reader:
#             data.append(row)
#     return data


# # Example usage:
# directory = "~/msba/mgta403/practice"
# file_name = "file.csv"
# directory = os.path.expanduser(directory)

# data = load_csv(directory, file_name)
# for row in data[:5]:  # print first 5 rows
#     print(row)


# import pandas as pd

# df = pd.read_csv("data/file.csv")
# print(df.head())

def convert(values):
    try:
        return [float(v) for v in values]
    except ValueError:
        return values

def load_csv(filename):
    with open(filename, "r") as file:
        lines = file.readlines()

    header_lst = [col.strip() for col in lines[0].split(",")]
    data_dct = {col.strip(): [] for col in header_lst}

    for line in lines[1:]:
        values = convert([val.strip() for val in line.split(",")])
        for i, header in enumerate(header_lst):
            data_dct[header].append(values[i])

    return data_dct

dct = load_csv("data/file.csv")

print(dct)


## mean
def mean_list(lst):
    return sum(lst) / len(lst)
print(mean_list(dct["a"]))
mean_dct = {key: mean_list(dct[key]) for key in dct.keys()}
print(mean_dct)
mean_dct = {}
for key in dct.keys():
    mean_dct[key] = mean_list(dct[key])
###
#variance
def variance_list(lst):
    