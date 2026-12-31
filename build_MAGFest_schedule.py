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

# 1. Separate magname and gaylordname (inside parentheses)
room_has_event_name = df["room"].str.endswith(")") & df["room"].str.contains("(", regex=False)
room_sep = df["room"].str.partition("(")  # pull mag room name into 1st column, ( into 2nd, gaylord name into 3rd
room_sep[2] = room_sep[2].str.rpartition(")")[0]  # drop trailing ) from col 3
room_sep[2] = room_sep[0].mask(room_has_event_name,room_sep[2]) # if no magname move single name to gaylord name col
room_sep[0] = room_sep[0].where(room_has_event_name, "") # then replace it with "" in magname column
#room_sep.columns = ["mag room name", "paren", "gaylord room"]


# Combine back into your original DataFrame
# df = pd.concat([df, room_sep[['mag room name', 'gaylord room']]], axis=1)
df[['mag function space', 'gaylord room']] = room_sep[[0, 2]]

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



