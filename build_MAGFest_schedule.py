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
# Separate magname and gaylordname (inside parentheses), make new columns
room_has_event_name = df["room"].str.endswith(")") & df["room"].str.contains("(", regex=False)
room_sep = df["room"].str.partition("(").set_axis(['magname', 'sep', 'gaylordname'], axis=1)  # pull mag room name into 1st column, ( into 2nd, gaylord name into 3rd
room_sep['gaylordname'] = room_sep['gaylordname'].str.rpartition(")")[0]  # drop trailing ) from col 3
room_sep['gaylordname'] = room_sep['magname'].mask(room_has_event_name,room_sep['gaylordname']) # if no magname move single name to gaylord name col
room_sep['magname'] = room_sep['magname'].where(room_has_event_name, "") # then replace it with "" in magname column

room_sep['how many'] = room_sep.groupby('gaylordname')['magname'].transform('nunique')


df[['mag function space', 'gaylord room', 'mag fns sharing gaylord rm']] = room_sep[['magname', 'gaylordname','how many']]


# simplify day split - break events at midnight into two events. Add start time to secoond part name?





def split_midnight_events(df):
    rows = []
    for _, row in df.iterrows():
        curr_start = row["start"]
        while curr_start.date() < row["end"].date():
            end_of_day = pd.Timestamp.combine(curr_start.date(), pd.Timestamp.max.time()).floor("min")
            new_row = row.copy()
            new_row["start"] = curr_start
            new_row["end"] = end_of_day
            new_row["title"] = f"{row['title']} (cont. ?)"
            rows.append(new_row)
            curr_start = pd.Timestamp.combine(curr_start.date() + pd.Timedelta(days=1), pd.Timestamp.min.time())
        
        last_row = row.copy()
        last_row["start"] = curr_start
        rows.append(last_row)
    return pd.DataFrame(rows)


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



