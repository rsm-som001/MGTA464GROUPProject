import pandas as pd
import matplotlib.pyplot as plt

data = pd.read_csv("/home/jovyan/msba/mgta451/Rogers_022824.csv")

print(data.head())


# 1- Plot how many customers entered the store in every 15 minutes from 7AM-11:00PM. Then, calculate how many customers entered the store per hour on average.

data["purchase_datetime"] = pd.to_datetime(data["purchase_datetime"])
data["entry_time"] = data["purchase_datetime"] - pd.to_timedelta(
    data["trip_duration_mins"], unit="m"
)
start_time = pd.Timestamp("2024-02-28 07:00:00")
end_time = pd.Timestamp("2024-02-28 23:00:00")
filtered_data = data[
    (data["entry_time"] >= start_time) & (data["entry_time"] <= end_time)
]

filtered_data.set_index("entry_time", inplace=True)
customers_per_15min = filtered_data["group_size"].resample("15T").sum().fillna(0)

### Plotting
plt.figure(figsize=(12, 6))
customers_per_15min.plot(kind="bar", width=0.8, color="skyblue")
plt.title("Number of Customers Entering Store Every 15 Minutes (7AM-11PM)")
plt.xlabel("Time")
plt.ylabel("Number of Customers")
plt.xticks(rotation=45)
plt.tight_layout()
plt.show()

### Calculate average customers per hour
customers_per_hour = customers_per_15min.resample("1H").sum()
average_customers_per_hour = customers_per_hour.mean()
print(f"Average number of customers per hour: {average_customers_per_hour:.2f}")

# 2- Take the average of trip_duration_mins, considering the group size. What is the average flow time of a customer, i.e., on average, how many minutes a customer spends in the store?

### Collapse to session-level data
sessions = data.groupby("session_id", as_index=False).agg(
    {"trip_duration_mins": "first", "group_size": "first"}
)
print(sessions.head())


### Calculate average flow time per customer
total_flow_time = (sessions["trip_duration_mins"] * sessions["group_size"]).sum()
total_customers = sessions["group_size"].sum()
average_flow_time_per_customer = total_flow_time / total_customers

print(f"Average flow time per customer: {average_flow_time_per_customer:.2f} minutes")

# 3- From 7AM till 11PM, draw the inventory build-up diagram.
### Clean up columns
data["purchase_datetime"] = pd.to_datetime(data["purchase_datetime"])
data["trip_duration_mins"] = pd.to_numeric(data["trip_duration_mins"], errors="coerce")
data["group_size"] = pd.to_numeric(data["group_size"], errors="coerce")

### Collapse to session-level (one row per trip)
sessions = data.groupby("session_id", as_index=False).agg(
    {"purchase_datetime": "first", "trip_duration_mins": "first", "group_size": "first"}
)
sessions["entry_time"] = sessions["purchase_datetime"] - pd.to_timedelta(
    sessions["trip_duration_mins"], unit="m"
)
sessions["exit_datetime"] = sessions["purchase_datetime"]

### Build a list of events (+group_size at entry, -group_size at exit)
events = []
for _, row in sessions.iterrows():
    events.append((row["entry_time"], row["group_size"]))  # Fixed column name
    events.append((row["exit_datetime"], -row["group_size"]))

events_df = pd.DataFrame(events, columns=["time", "delta"]).sort_values("time")

### Build step curve (inventory in store over time)
inventory = []
current = 0
for t, change in events_df.itertuples(index=False):
    current += change
    inventory.append((t, current))

inventory_df = pd.DataFrame(inventory, columns=["time", "customers"])

### Plot
plt.figure(figsize=(12, 6))
plt.step(inventory_df["time"], inventory_df["customers"], where="post", color="blue")
plt.title("Inventory Build-up Diagram (Customers in Store)")
plt.xlabel("Time of Day")
plt.ylabel("Number of Customers in Store")
plt.xlim(pd.Timestamp("2024-02-28 07:00:00"), pd.Timestamp("2024-02-28 23:00:00"))
plt.grid(True, linestyle="--", alpha=0.6)
plt.tight_layout()
plt.show()


# 4- Calculate the total time summed up over all customers, i.e., the area under the inventory build-up diagram. Then, calculate the Inventory (or, the average inventory).
### Calculate total time summed up over all customers (area under the curve)
total_time = 0
for i in range(1, len(inventory_df)):
    duration = (
        inventory_df["time"].iloc[i] - inventory_df["time"].iloc[i - 1]
    ).total_seconds() / 60  # Duration in minutes
    total_time += inventory_df["customers"].iloc[i - 1] * duration
average_inventory = total_time / ((end_time - start_time).total_seconds() / 60)
print(
    f"Total time summed over all customers (area under the curve): {total_time:.2f} minutes"
)

print(
    f"Average inventory (average number of customers in store): {average_inventory:.2f}"
)

### Calculate the total duration of the analysis window
analysis_duration = (
    pd.Timestamp("2024-02-28 23:00:00") - pd.Timestamp("2024-02-28 07:00:00")
).total_seconds() / 60  # Duration in minutes
print(f"Total duration of the analysis window: {analysis_duration:.2f} minutes")
### Calculate average inventory
average_inventory = total_time / analysis_duration
print(
    f"Average inventory (average number of customers in store): {average_inventory:.2f}"
)


# 5- Check the Little’s Law using the answers from above.
I = average_inventory  # average number in system
T = average_flow_time_per_customer  # mean time in system; with session data this is trip_duration_mins
R = (
    total_customers / analysis_duration
)  # throughput = average arrival rate over the window = (total entering customers)/window length

calculated_I = R * T
print(f"Calculated I (from Little's Law): {calculated_I:.2f}")
print(f"Average Inventory (I): {I:.2f}")
