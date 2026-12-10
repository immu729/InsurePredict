"""Raw feature contract for the cross-sell dataset and inference."""
TARGET = "Response"
NUMERIC = ("Age", "Annual_Premium", "Vintage")
BINARY = ("Driving_License", "Previously_Insured")
CODED = {"Region_Code": (0, 52), "Policy_Sales_Channel": (1, 163)}
CATEGORICAL = {
    "Gender": ("Female", "Male"),
    "Vehicle_Age": ("< 1 Year", "1-2 Year", "> 2 Years"),
    "Vehicle_Damage": ("No", "Yes"),
}
FEATURES = (
    "Gender", "Age", "Driving_License", "Region_Code", "Previously_Insured",
    "Vehicle_Age", "Vehicle_Damage", "Annual_Premium", "Policy_Sales_Channel", "Vintage",
)
BOUNDS = {"Age": (18, 100), "Annual_Premium": (0, 1_000_000), "Vintage": (0, 3_650)}
LABELS = {
    "Gender": "Gender", "Age": "Customer age", "Driving_License": "Driving licence",
    "Region_Code": "Region code", "Previously_Insured": "Previously insured",
    "Vehicle_Age": "Vehicle age", "Vehicle_Damage": "Vehicle damage",
    "Annual_Premium": "Annual premium", "Policy_Sales_Channel": "Sales channel",
    "Vintage": "Customer tenure",
}
