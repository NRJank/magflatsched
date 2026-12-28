import urllib.request
import xml.etree.ElementTree as ET
import pandas as pd

# magfest provided XML schedule location in txt file
with open("XMLscheduleURL.txt", "r", encoding="utf-8") as file:
    url = file.read().strip() #string

#print (url)

with urllib.request.urlopen(url) as response:
    xml_data = response.read()

df = pd.read_xml(url, parser='etree', xpath=".//event").set_index("id")

df['date'] = pd.to_datetime(df['date'], format="ISO8601", utc=False) #datetime
df['duration'] = pd.to_timedelta(df['duration']+":00") #timedelta
#df['start'] = pd.to_timedelta(df['start']+":00") #string
df['end'] = df['date'] + df['duration'] #datetime

df['time_slot'] = df["date"].dt.strftime("%H:%M")  #hh:mm from starttime, same as start?

df['day'] = df['date'].dt.day_name()  #day as name
df['day #'] = ((df['date'].dt.day_of_week-3)%7)+1 #event day as number,  thurs = day 1   

#sort by start time
df = df.sort_values(['day','date','room','title']) 

# simpify room names to split out physical room from event room

testdf = pd.DataFrame(
                    {'room': ['Pathfinder Society (National Harbor 12/13)', 
                            'Starfinder Society (National Harbor 12/13)', 
                            'Belvedere Lobby Bar','Arcade - Tournaments 1 (Expo Hall D)',
                            'Arcade - Tournaments 2 (Expo Hall D)', 
                            'Arcade - Tournaments 3 (Expo Hall D)',
                            'Arcade - Tournaments 4(Expo Hall D)']}
                    )

# 1. Extract "name 1" (outside) and "name 2" (inside parentheses)
extracted = testdf['room'].str.extract(r'^(.*?)(?:\s*\((.*?)\))?$')
extracted.columns = ['name_1', 'name_2']

room_has_event_name = testdf["room"].str.endswith(")") & testdf["room"].str.contains("(", regex=False)
room_sep = testdf["room"].str.partition("(")
room_sep[2]=room_sep[2].str.rpartition(")")[0]

# 3. Assign Group 1 and Group 2 based on the condition
testdf["group_1"] = room_sep[0].str.rstrip().where(room_has_event_name, testdf["room"])
testdf["group_2"] = room_sep[2].str[:-1].where(room_has_event_name, None)


# 2. Identify rows where "(name 2)" was missing (resulting in NaN)
missing_mask = extracted['name_2'].isna()

# 3. Shift "name_1" to "name_2" and replace "name_1" with an empty string
extracted.loc[missing_mask, 'name_2'] = extracted.loc[missing_mask, 'name_1']
extracted.loc[missing_mask, 'name_1'] = ''

# Combine back into your original DataFrame
testdf = pd.concat([testdf, extracted], axis=1)


# FIXME check for duplicate bookings (multiple events in large space 
# or during long event and not individually scheduled)


#just do day 1 for now.  need to split over midnight later
df1 = df[df["day #"] == 1]
timetable1 = pd.pivot_table(df1,
                            index="time_slot", columns="room",
                            values="title",
                            fill_value = '',
                            aggfunc=lambda x: list(x.dropna().unique()))

timetable1.to_excel("conference_schedule.xlsx")



#print(list(df.columns))
#print(list(df.dtypes))
#cols = ['day', 'day #', 'time_slot','start','date', 'duration','enddate']
#print(df[cols])
#print(df[cols].dtypes)

#print(timetable1)

#print(timetable1.to_markdown(tablefmt="grid"))



