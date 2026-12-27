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



