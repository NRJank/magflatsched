import urllib.request
import xml.etree.ElementTree as ET
import pandas as pd

def get_xml_schedule_from_url_filename (urlfile):
    with open(urlfile, "r", encoding="utf-8") as file:
        url = file.read().strip() #string

    with urllib.request.urlopen(url) as response:
        xml_data = response.read()

    return pd.read_xml(url, parser='etree', xpath=".//event").set_index("id")
    

def parse_datesandtimes(df):
    # expects date and duration columns
    df['date'] = pd.to_datetime(df['date'], format="ISO8601", utc=False) #datetime
    df['duration'] = pd.to_timedelta(df['duration']+":00") #timedelta
    df['end'] = df['date'] + df['duration'] #datetime
    df['time_slot'] = df["date"].dt.strftime("%H:%M")  #hh:mm from starttime, same as start?
    df['day'] = df['date'].dt.day_name()  #day as name
    df['day #'] = ((df['date'].dt.day_of_week-3)%7)+1 #event day as number,  thurs = day 1   
    return df

def split_roomnames (df):
    # Separate magname and gaylordname (inside parentheses), make new columns
    room_has_event_name = df["room"].str.endswith(")") & df["room"].str.contains("(", regex=False)
    room_sep = df["room"].str.partition("(").set_axis(['magname', 'sep', 'gaylordname'], axis=1)  # pull mag room name into 1st column, ( into 2nd, gaylord name into 3rd
    room_sep['gaylordname'] = room_sep['gaylordname'].str.rpartition(")")[0]  # drop trailing ) from col 3
    room_sep['gaylordname'] = room_sep['magname'].mask(room_has_event_name,room_sep['gaylordname']) # if no magname move single name to gaylord name col
    room_sep['magname'] = room_sep['magname'].where(room_has_event_name, "") # then replace it with "" in magname column

    room_sep['how many'] = room_sep.groupby('gaylordname')['magname'].transform('nunique')


    df[['mag function space', 'gaylord room', 'mag fns sharing gaylord rm']] = room_sep[['magname', 'gaylordname','how many']]
    return df

def split_midnight_events(df):
    # find events extending past midnight, split into sep events
    # return df with new splits appended 
    next_midnight = df['date'].dt.normalize() + pd.Timedelta(days=1)
    must_split = df['end'] > next_midnight

    splits = df[must_split]

    #trim main event to stop at next_midnight. 
    #   reduce duration to next_midnight - date
    #   replace end with midnight
    df['duration'] = df['duration'].mask(must_split,next_midnight - df['date'])
    df['end'] = df['end'].mask(must_split, next_midnight)

#    next_midnight = next_midnight[must_split]
    #take splits and make backend for appending to df
    # set date to next_midnight
    splits['date'] = next_midnight[must_split]
    splits['time_slot'] = splits["date"].dt.strftime("%H:%M")  #hh:mm from starttime, same as start?
    splits['day'] = splits['date'].dt.day_name()  #day as name
    splits['day #'] = ((splits['date'].dt.day_of_week-3)%7)+1 #event day as number,  thurs = day 1
    splits['duration'] = splits['end'] - next_midnight[must_split]
    # reduce duration to end-mdinight

    df = pd.concat([df,splits], ignore_index=True)

    ## after first split check for anything with duration >24, rerun recursively
    next_midnight = df['date'].dt.normalize() + pd.Timedelta(days=1)
    must_split = df['end'] > next_midnight
    
    if must_split.any():
        df = split_midnight_events(df)
    
    return df

def timeable_to_excelfile(df, filename):
    #dump to a simple excel file 1 day per sheet

    for day in range(1,1+max(df['day #'])):
        timetable = pd.pivot_table(df[df["day #"] == day],
                                index="time_slot", columns="room",
                                values="title",
                                fill_value = '',
                                aggfunc=lambda x: list(x.dropna().unique()))
        if day == 1:
            with pd.ExcelWriter(filename) as writer:
                timetable.to_excel(writer, sheet_name=f'Day {day}' )
        else:
            with pd.ExcelWriter(filename, mode="a") as writer:
                timetable.to_excel(writer, sheet_name=f'Day {day}' )



if __name__ == "__main__":

    # magfest provided XML schedule location in txt file
    df = get_xml_schedule_from_url_filename("XMLscheduleURL.txt")
    df = parse_datesandtimes(df) 

    #sort by start time
    df = df.sort_values(['day','date','room','title']) 

    df = split_roomnames(df)



    # simpify room names to split out physical room from event room

    # testroomdf = pd.DataFrame(
    #                     {
    #                      'room': ['Pathfinder Society (National Harbor 12/13)', 
    #                             'Starfinder Society (National Harbor 12/13)', 
    #                             'Belvedere Lobby Bar','Arcade - Tournaments 1 (Expo Hall D)',
    #                             'Arcade - Tournaments 2 (Expo Hall D)', 
    #                             'Arcade - Tournaments 3 (Expo Hall D)',
    #                             'Arcade - Tournaments 4(Expo Hall D)']
    #                      }
    #                     )

    # testtimesdf = pd.DataFrame([
    #                     {"event": "one -no", "date": "2027-01-07T10:00:00-05:00", "duration": "2:00"},
    #                     {"event": "two-yes", "date": "2027-01-07T22:00:00-05:00", "duration": "4:00"},
    #                     {"event": "three-no", "date": "2027-01-07T23:00:00-05:00", "duration": "1:00"},
    #                     {"event": "four-yes", "date": "2027-01-07T10:00:00-05:00", "duration": "48:00"},
    #                     {"event": "five-yes", "date": "2027-01-07T23:00:00-05:00", "duration": "25:00"},
    #                     ])
    # testtimesdf = parse_datesandtimes(testtimesdf) 

    # simplify day split - break events at midnight into two events. Add start time to secoond part name?
    df = split_midnight_events(df)

    # FIXME check for duplicate bookings (multiple events in large space 
    # or during long event and not individually scheduled)

    ### OUTPUT

    #simle excel file
    timeable_to_excelfile(df, 'conference_schedule.xlsx')

#    timetable1.to_excel("conference_schedule.xlsx")



    #print(list(df.columns))
    #print(list(df.dtypes))
    #cols = ['day', 'day #', 'time_slot','start','date', 'duration','enddate']
    #print(df[cols])
    #print(df[cols].dtypes)

    #print(timetable1)

    #print(timetable1.to_markdown(tablefmt="grid"))



