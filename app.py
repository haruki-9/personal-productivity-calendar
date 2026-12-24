
import streamlit as st
import sqlite3
from datetime import date, datetime
from streamlit_calendar import calendar

# ---------------- PAGE CONFIG ----------------

st.set_page_config(
    page_title="My Personal Calendar",
    page_icon="📅",
    layout="wide"
)

# ---------------- DATABASE ----------------

conn = sqlite3.connect("calendar.db", check_same_thread=False)
cursor = conn.cursor()

cursor.execute("""
CREATE TABLE IF NOT EXISTS tasks (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    title TEXT,
    description TEXT,
    task_date TEXT,
    task_time TEXT,
    completed INTEGER DEFAULT 0
)
""")

conn.commit()


# ---------------- FUNCTIONS ----------------

def get_tasks():
    cursor.execute("SELECT * FROM tasks")
    return cursor.fetchall()


def add_task(title, description, task_date, task_time):
    cursor.execute("""
        INSERT INTO tasks
        (title, description, task_date, task_time)
        VALUES (?, ?, ?, ?)
    """, (title, description, task_date, task_time))
    conn.commit()


def delete_task(task_id):
    cursor.execute(
        "DELETE FROM tasks WHERE id = ?",
        (task_id,)
    )
    conn.commit()


def update_task(task_id, status):
    cursor.execute(
        "UPDATE tasks SET completed = ? WHERE id = ?",
        (status, task_id)
    )
    conn.commit()


# ---------------- SESSION STATE ----------------

if "selected_date" not in st.session_state:
    st.session_state.selected_date = str(date.today())

if "selected_task" not in st.session_state:
    st.session_state.selected_task = None


# ---------------- HEADER ----------------

st.title("📅 My Personal Calendar")

st.write(
    "Plan your days. Organize your tasks. Stay productive."
)

st.divider()


# ---------------- SIDEBAR ----------------

st.sidebar.title("⚙️ Calendar Settings")

st.sidebar.write("Manage your daily schedule here.")

if st.sidebar.button("📅 Go to Today"):
    st.session_state.selected_date = str(date.today())
    st.session_state.selected_task = None
    st.rerun()


# ---------------- CALENDAR DATA ----------------

tasks = get_tasks()

events = []

for task in tasks:

    task_id, title, description, task_date, task_time, completed = task

    events.append({
        "id": str(task_id),
        "title": ("✅ " if completed else "") + title,
        "start": task_date + (
            "T" + task_time if task_time else ""
        ),
        "allDay": not bool(task_time),
        "backgroundColor": (
            "#16A34A" if completed else "#2563EB"
        ),
        "borderColor": (
            "#16A34A" if completed else "#2563EB"
        )
    })


# ---------------- CALENDAR ----------------

st.subheader("Your Schedule")

calendar_options = {
    "headerToolbar": {
        "left": "prev,next today",
        "center": "title",
        "right": "dayGridMonth,timeGridWeek,timeGridDay"
    },
    "initialView": "dayGridMonth",
    "selectable": True,
    "editable": False,
    "height": 650
}

calendar_result = calendar(
    events=events,
    options=calendar_options,
    callbacks=["dateClick", "eventClick"],
    key="my_calendar"
)


# ---------------- HANDLE DATE CLICK ----------------

if calendar_result:

    date_click = calendar_result.get("dateClick")

    if date_click:

        if isinstance(date_click, dict):

            clicked_date = (
                date_click.get("dateStr")
                or date_click.get("date")
            )

        else:
            clicked_date = date_click

        if clicked_date:

            st.session_state.selected_date = str(
                clicked_date
            )[:10]

            st.session_state.selected_task = None


# ---------------- HANDLE EVENT CLICK ----------------

if calendar_result:

    event_click = calendar_result.get("eventClick")

    if event_click:

        event_data = event_click.get(
            "event", event_click
        )

        if event_data.get("id"):

            st.session_state.selected_task = int(
                event_data["id"]
            )

            event_start = event_data.get("start")

            if event_start:
                st.session_state.selected_date = str(
                    event_start
                )[:10]


# ---------------- TASK MANAGEMENT ----------------

st.divider()

col1, col2 = st.columns(2)


# ---------------- ADD TASK ----------------

with col1:

    st.subheader("➕ Add a New Task")

    with st.form("add_task_form"):

        task_title = st.text_input("Task Title")

        task_description = st.text_area(
            "Description",
            placeholder="What do you need to accomplish?"
        )

        task_date = st.date_input(
            "Select Date",
            value=date.fromisoformat(
                st.session_state.selected_date
            ),
            key=f"task_date_{st.session_state.selected_date}"
        )

        task_time = st.time_input(
            "Select Time",
            value=datetime.strptime(
                "09:00", "%H:%M"
            ).time()
        )

        all_day = st.checkbox("All-day task")

        submitted = st.form_submit_button(
            "Add Task",
            use_container_width=True
        )

        if submitted:

            if task_title.strip():

                add_task(
                    task_title.strip(),
                    task_description,
                    str(task_date),
                    "" if all_day else task_time.strftime("%H:%M")
                )

                st.success("Task added successfully!")
                st.rerun()

            else:
                st.error("Please enter a task title.")


# ---------------- VIEW DAILY TASKS ----------------

with col2:

    selected_date = st.session_state.selected_date

    st.subheader(f"📌 Tasks for {selected_date}")

    cursor.execute("""
        SELECT * FROM tasks
        WHERE task_date = ?
        ORDER BY task_time
    """, (selected_date,))

    daily_tasks = cursor.fetchall()

    if daily_tasks:

        for task in daily_tasks:

            (
                task_id,
                title,
                description,
                task_date,
                task_time,
                completed
            ) = task

            with st.container(border=True):

                if completed:
                    st.markdown(f"~~{title}~~")
                else:
                    st.markdown(f"**{title}**")

                if task_time:
                    st.caption("🕒 " + task_time)
                else:
                    st.caption("📅 All day")

                if description:
                    st.write(description)

                is_completed = st.checkbox(
                    "Completed",
                    value=bool(completed),
                    key=f"complete_{task_id}"
                )

                if is_completed != bool(completed):

                    update_task(
                        task_id,
                        int(is_completed)
                    )

                    st.rerun()

                if st.button(
                    "🗑️ Delete Task",
                    key=f"delete_{task_id}"
                ):

                    delete_task(task_id)
                    st.rerun()

    else:

        st.info(
            "No tasks planned for this day. Add something!"
        )


# ---------------- PRODUCTIVITY ----------------

st.divider()

st.subheader("📊 Your Productivity")

tasks = get_tasks()

total_tasks = len(tasks)

completed_tasks = sum(
    task[5] for task in tasks
)

pending_tasks = total_tasks - completed_tasks

c1, c2, c3 = st.columns(3)

c1.metric("Total Tasks", total_tasks)

c2.metric("Completed", completed_tasks)

c3.metric("Pending", pending_tasks)

if total_tasks > 0:

    st.progress(
        completed_tasks / total_tasks
    )

    st.caption(
        f"{completed_tasks} out of {total_tasks} tasks completed."
    )

else:

    st.info("Start adding tasks to track your productivity!")


# ---------------- CLOSE DATABASE ----------------
conn.close()
