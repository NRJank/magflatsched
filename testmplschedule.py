import textwrap
import matplotlib.dates as mdates
import matplotlib.patches as patches
import matplotlib.pyplot as plt
import pandas as pd

# --- 1. SAMPLE DATA (Irregular times, overlaps, midnight crossover) ---
data = {
    'room ': [
        'Main Hall',
        'Main Hall',
        'Main Hall',
        'Lab A',
        'Lab A',
        'Lounge',
    ],  # Intentional trailing space
    'event': [
        'Opening Keynote',
        'Late Night Hackathon',
        'VIP Afterparty',
        'Workshop 1',
        'Workshop 2 (Overlap)',
        'Overnight Chill',
    ],
    'start': [
        '2026-05-01 18:00',
        '2026-05-01 22:30',
        '2026-05-01 23:00',
        '2026-05-01 19:15',
        '2026-05-01 20:00',
        '2026-05-01 23:30',
    ],
    'end': [
        '2026-05-01 20:30',
        '2026-05-02 03:00',
        '2026-05-02 01:30',
        '2026-05-01 21:45',
        '2026-05-01 22:15',
        '2026-05-02 04:00',
    ],
    'category': ['Keynote', 'Tech', 'Social', 'Workshop', 'Workshop', 'Social'],
}
df = pd.DataFrame(data)

# PARSE DATES
df.columns = df.columns.str.strip().str.lower()
df['start'] = pd.to_datetime(df['start'])
df['end'] = pd.to_datetime(df['end'])


# --- 3. RESOLVE OVERLAPS WITHIN EACH ROOM ---
def assign_sublanes(group):
    group = group.sort_values('start').copy()
    lane_ends = []  # Tracks when each sub-lane becomes free
    lanes = []
    for _, row in group.iterrows():
        placed = False
        for i, end_time in enumerate(lane_ends):
            if row['start'] >= end_time:  # No overlap; reuse this lane
                lanes.append(i)
                lane_ends[i] = row['end']
                placed = True
                break
        if not placed:  # Overlap detected; open a new sub-lane
            lanes.append(len(lane_ends))
            lane_ends.append(row['end'])
    group['sublane'] = lanes
    group['total_lanes'] = len(lane_ends)
    return group


df = df.groupby('room', group_keys=False).apply(assign_sublanes)

# --- 4. VISUAL STYLING & PLOTTING ---
rooms = sorted(df['room'].unique())
room_to_y = {room: i for i, room in enumerate(rooms)}
colors = {
    'Keynote': '#4A90E2',
    'Tech': '#50E3C2',
    'Social': '#F5A623',
    'Workshop': '#B8E986',
}

fig, ax = plt.subplots(figsize=(14, len(rooms) * 2.2), dpi=150)
fig.patch.set_facecolor('#F8F9FA')
ax.set_facecolor('#FFFFFF')

row_height = 0.8

for _, row in df.iterrows():
    y_base = room_to_y[row['room']] - (row_height / 2)
    lane_h = row_height / row['total_lanes']
    y_pos = y_base + (row['sublane'] * lane_h)

    start_num = mdates.date2num(row['start'])
    duration = mdates.date2num(row['end']) - start_num

    # Draw styled rounded rectangle for the event
    rect = patches.FancyBboxPatch(
        (start_num, y_pos + 0.02),
        duration,
        lane_h - 0.04,
        boxstyle='round,pad=0.01,rounding_size=0.02',
        facecolor=colors.get(row['category'], '#CCCCCC'),
        edgecolor='#333333',
        linewidth=1,
        alpha=0.9,
    )
    ax.add_patch(rect)

    # Add wrapped text label inside the block
    label = f"{row['event']}\n({row['start'].strftime('%H:%M')}?{row['end'].strftime('%H:%M')})"
    wrapped_label = '\n'.join(textwrap.wrap(label, width=22))
    ax.text(
        start_num + duration / 2,
        y_pos + lane_h / 2,
        wrapped_label,
        ha='center',
        va='center',
        fontsize=8.5,
        fontweight='bold',
        color='#1A1A1A',
    )

# Configure Axes & Multiday Formatting
ax.set_yticks(range(len(rooms)))
ax.set_yticklabels(rooms, fontsize=11, fontweight='bold')
ax.set_ylim(-0.6, len(rooms) - 0.4)
ax.invert_yaxis()  # Top-to-bottom room order

# Set X-axis limits with slight padding
ax.set_xlim(
    mdates.date2num(df['start'].min() - pd.Timedelta(hours=1)),
    mdates.date2num(df['end'].max() + pd.Timedelta(hours=1)),
)

# Format X-axis to show Date + Hour across midnight boundaries
ax.xaxis.set_major_locator(mdates.HourLocator(interval=2))
ax.xaxis.set_major_formatter(mdates.DateFormatter('%b %d\n%H:%M'))

# Highlight Midnight Boundaries with a vertical dashed line
midnights = pd.date_range(
    df['start'].min().ceil('D'), df['end'].max().floor('D'), freq='D'
)
for mid in midnights:
    ax.axvline(
        mdates.date2num(mid),
        color='#D0021B',
        linestyle='--',
        linewidth=1.5,
        label='Midnight',
    )

# Horizontal dividers between rooms
for y in range(len(rooms) - 1):
    ax.axhline(y + 0.5, color='#E0E0E0', linestyle='-', linewidth=1)

ax.grid(axis='x', linestyle=':', alpha=0.6)
ax.set_title(
    'Multiday Room Timetable', fontsize=14, fontweight='bold', pad=15
)
plt.tight_layout()
plt.savefig('timetable.png')
plt.show()
