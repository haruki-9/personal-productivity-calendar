
import streamlit as st
from datetime import date, datetime
from streamlit_calendar import calendar
from supabase import create_client, Client

# ---------------- PAGE CONFIG ----------------

st.set_page_config(
    page_title="My Personal Calendar",
    page_icon="📅",
    layout="wide"
)

# ---------------- SUPABASE CONNECTION ----------------

@st.cache_resource
def get_supabase():

    url = st.secrets["SUPABASE_URL"]
    key = st.secrets["SUPABASE_SECRET_KEY"]

    return create_client(url, key)


try:
    supabase: Client = get_supabase()

except Exception as e:
    st.error("Could not connect to Supabase.")
    st.error(str(e))
    st.stop()


# ---------------- DATABASE FUNCTIONS ----------------

def get_tasks():

    response = (
        supabase
        .table("tasks")
        .select("*")
        .order("task_date")
        .order("task_time")
        .execute()
    )

    return response.data


def add_task(title, description, task_date, task_time):

    supabase.table("tasks").insert({
        "title": title,
        "description": description,
        "task_date": task_date,
        "task_time": task_time,
        "completed": False
    }).execute()


def delete_task(task_id):

    supabase.table("tasks") \
        .delete() \
        .eq("id", task_id) \
        .execute()


def update_task(task_id, status):

    supabase.table("tasks") \
        .update({"completed": bool(status)}) \
        .eq("id", task_id) \
        .execute()


def get_daily_tasks(selected_date):

    response = (
        supabase
        .table("tasks")
        .select("*")
        .eq("task_date", selected_date)
        .order("task_time")
        .execute()
    )

    return response.data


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

try:
    tasks = get_tasks()

except Exception as e:
    st.error("Unable to retrieve tasks from Supabase.")
    st.error(str(e))
    st.stop()


events = []

for task in tasks:

    task_id = task["id"]
    title = task["title"]
    task_date = str(task["task_date"])
    task_time = task["task_time"]
    completed = task["completed"]

    # Format task time
    start_time = ""

    if task_time:
        start_time = "T" + str(task_time)[:8]

    events.append({

        "id": str(task_id),

        "title": ("✅ " if completed else "") + title,

        "start": task_date + start_time,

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

                try:

                    add_task(
                        task_title.strip(),

                        task_description,

                        str(task_date),

                        None if all_day else task_time.strftime("%H:%M")
                    )

                    st.success("Task added successfully!")

                    st.rerun()

                except Exception as e:

                    st.error("Unable to save your task.")
                    st.error(str(e))

            else:

                st.error("Please enter a task title.")


# ---------------- VIEW DAILY TASKS ----------------

with col2:

    selected_date = st.session_state.selected_date

    st.subheader(f"📌 Tasks for {selected_date}")

    try:

        daily_tasks = get_daily_tasks(selected_date)

    except Exception as e:

        st.error("Unable to load daily tasks.")
        st.error(str(e))
        daily_tasks = []

    if daily_tasks:

        for task in daily_tasks:

            task_id = task["id"]

            title = task["title"]

            description = task["description"] or ""

            task_time = task["task_time"]

            completed = task["completed"]

            with st.container(border=True):

                if completed:

                    st.markdown(f"~~{title}~~")

                else:

                    st.markdown(f"**{title}**")

                if task_time:

                    st.caption(
                        "🕒 " + str(task_time)[:5]
                    )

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

                    try:

                        update_task(
                            task_id,
                            is_completed
                        )

                        st.rerun()

                    except Exception as e:

                        st.error("Unable to update task.")
                        st.error(str(e))

                if st.button(
                    "🗑️ Delete Task",

                    key=f"delete_{task_id}"
                ):

                    try:

                        delete_task(task_id)

                        st.success("Task deleted!")

                        st.rerun()

                    except Exception as e:

                        st.error("Unable to delete task.")
                        st.error(str(e))

    else:

        st.info(
            "No tasks planned for this day. Add something!"
        )


# ---------------- PRODUCTIVITY ----------------

st.divider()

st.subheader("📊 Your Productivity")

try:

    tasks = get_tasks()

    total_tasks = len(tasks)

    completed_tasks = sum(
        1 for task in tasks if task["completed"]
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

        st.info(
            "Start adding tasks to track your productivity!"
        )

except Exception as e:

    st.error("Unable to load productivity statistics.")
    st.error(str(e))
