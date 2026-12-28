import pandas as pd
import numpy as np

# 1. Sample Data (Includes overlaps, non-uniform times, and midnight crossover)
data = [
    {"room": "Main Hall", "title": "Opening Keynote", "start": "2026-10-12 09:15", "end": "2026-10-12 10:45", "color": "#d1e7dd"},
    {"room": "Main Hall", "title": "VIP Meet & Greet", "start": "2026-10-12 10:00", "end": "2026-10-12 11:30", "color": "#f8d7da"}, # Overlaps Keynote
    {"room": "Main Hall", "title": "Late Night Hackathon", "start": "2026-10-12 22:00", "end": "2026-10-13 02:30", "color": "#cfe2ff"}, # Crosses midnight
    {"room": "Workshop B", "title": "Python Deep Dive", "start": "2026-10-12 13:10", "end": "2026-10-12 15:20", "color": "#fff3cd"},
    {"room": "Workshop B", "title": "Morning Yoga", "start": "2026-10-13 07:30", "end": "2026-10-13 08:45", "color": "#e2d9f3"},
]
df = pd.DataFrame(data)
df["start"] = pd.to_datetime(df["start"])
df["end"] = pd.to_datetime(df["end"])

# 2. Split events that cross midnight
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

df_split = split_midnight_events(df)
df_split["date"] = df_split["start"].dt.date

# 3. Assign horizontal lanes for overlapping events within the same room & day
def assign_overlap_lanes(group):
    group = group.sort_values(by=["start", "end"]).copy()
    lanes = []  # Tracks end time of the last event in each lane
    lane_assignments = []

    for _, row in group.iterrows():
        placed = False
        for i, lane_end in enumerate(lanes):
            if row["start"] >= lane_end:
                lanes[i] = row["end"]
                lane_assignments.append(i)
                placed = True
                break
        if not placed:
            lanes.append(row["end"])
            lane_assignments.append(len(lanes) - 1)

    group["lane"] = lane_assignments
    # Calculate max concurrent lanes overlapping each specific event
    total_lanes = []
    for _, row in group.iterrows():
        overlapping = group[(group["start"] < row["end"]) & (group["end"] > row["start"])]
        total_lanes.append(overlapping["lane"].max() + 1)
    group["total_lanes"] = total_lanes
    return group

df_layout = df_split.groupby(["date", "room"], group_keys=False).apply(assign_overlap_lanes)

# 4. Generate HTML + CSS Grid
def render_timetable(df, px_per_min=0.8):
    rooms = sorted(df["room"].unique())
    dates = sorted(df["date"].unique())
    day_height = int(1440 * px_per_min)

    html = ["""
    <html><head><style>
        body { font-family: system-ui, sans-serif; margin: 20px; background: #f8f9fa; }
        .day-header { margin-top: 30px; font-size: 1.4em; font-weight: bold; }
        .timetable { display: grid; grid-template-columns: 60px repeat(""" + str(len(rooms)) + """, 1fr); 
                     border: 1px solid #ccc; background: white; }
        .room-header { font-weight: bold; text-align: center; padding: 10px; 
                       border-bottom: 2px solid #333; border-left: 1px solid #ddd; background: #eee; }
        .time-col { position: relative; height: """ + str(day_height) + """px; border-right: 1px solid #ccc; }
        .hour-mark { position: absolute; width: 100%; border-top: 1px solid #eee; font-size: 11px; color: #666; }
        .room-col { position: relative; height: """ + str(day_height) + """px; border-left: 1px solid #ddd; 
                    background-image: linear-gradient(to bottom, #f0f0f0 1px, transparent 1px);
                    background-size: 100% """ + str(60 * px_per_min) + """px; }
        .event { position: absolute; box-sizing: border-box; padding: 4px 6px; border-radius: 4px; 
                 border: 1px solid rgba(0,0,0,0.2); font-size: 12px; overflow: hidden; box-shadow: 0 1px 2px rgba(0,0,0,0.1); }
    </style></head><body>
    """]

    for d in dates:
        html.append(f"<div class='day-header'>{d.strftime('%A, %b %d, %Y')}</div>")
        html.append("<div class='timetable'><div></div>")
        for r in rooms:
            html.append(f"<div class='room-header'>{r}</div>")

        # Time axis column
        html.append("<div class='time-col'>")
        for h in range(24):
            top = h * 60 * px_per_min
            html.append(f"<div class='hour-mark' style='top:{top}px'>{h:02d}:00</div>")
        html.append("</div>")

        # Room columns
        day_df = df[df["date"] == d]
        for r in rooms:
            html.append("<div class='room-col'>")
            room_df = day_df[day_df["room"] == r]
            for _, ev in room_df.iterrows():
                start_min = ev["start"].hour * 60 + ev["start"].minute
                end_min = ev["end"].hour * 60 + ev["end"].minute
                if end_min == 0: end_min = 1440  # Handle 23:59 end
                
                top = start_min * px_per_min
                height = max((end_min - start_min) * px_per_min, 18) # Minimum readable height
                width = 100 / ev["total_lanes"]
                left = ev["lane"] * width

                time_str = f"{ev['start'].strftime('%H:%M')} - {ev['end'].strftime('%H:%M')}"
                html.append(f"""
                <div class='event' style='top:{top}px; height:{height}px; width:{width}%; left:{left}%; background:{ev["color"]};'>
                    <strong>{ev['title']}</strong><br><small>{time_str}</small>
                </div>
                """)
            html.append("</div>")
        html.append("</div>")

    html.append("</body></html>")
    return "".join(html)

with open("timetable.html", "w", encoding="utf-8") as f:
    f.write(render_timetable(df_layout))
