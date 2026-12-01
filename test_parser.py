
from datetime import date
from parser import parse_schedule


today = date(2026, 12, 1)


test_inputs = [

    "Every Monday and Thursday at 6pm until 30 January 2027",

    "Every day at 9am",

    "Every other Friday at 7:30 pm",

    "Every weekday at 8am for 2 weeks",

    "On the 31st of every month at 10am",

    "On the 1st and 15th of every month at 10am",

    "Every Sunday",

]


for sentence in test_inputs:

    print("\n--------------------------------")

    print("INPUT:", sentence)

    try:

        result = parse_schedule(sentence, today)

        print("PARSED RESULT:")

        for key, value in result.items():

            print(key, ":", value)

    except ValueError as e:

        print("ERROR:", e)
