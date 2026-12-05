import pandas as pd
import streamlit as st
from database import get_connection

st.set_page_config(page_title="ULDRS Library", page_icon="📚", layout="wide")

st.markdown("""
<style>
    [data-testid="stAppViewContainer"] {
        background: linear-gradient(160deg, #0A0F1E 0%, #101A33 100%);
    }
    [data-testid="stHeader"] { background: transparent; }
    [data-testid="stSidebar"] {
        background-color: #0D1530;
        border-right: 1px solid #1E2B4A;
    }
    [data-testid="stMetric"] {
        background: linear-gradient(145deg, #142042, #0F1A33);
        border: 1px solid #243457;
        border-left: 4px solid #38BDF8;
        border-radius: 12px;
        padding: 16px;
    }
    [data-testid="stMetricLabel"] { color: #93A4C3; }
    [data-testid="stMetricValue"] { color: #FFFFFF; }
    h1, h2, h3 { color: #F1F5FF; }
    button[kind="primary"], [data-testid="stFormSubmitButton"] > button[kind="primary"] {
        background: linear-gradient(90deg, #2563EB, #38BDF8);
        border: none;
        color: #FFFFFF;
        border-radius: 8px;
    }
    hr { border-color: #1E2B4A; }
</style>
""", unsafe_allow_html=True)

# ---------- Database helpers ----------
def run_query(sql, params=()):
    """Run a SELECT and return a pandas DataFrame."""
    conn = get_connection()
    try:
        cursor = conn.cursor()
        cursor.execute(sql, params)
        columns = [c[0] for c in cursor.description]
        rows = [list(r) for r in cursor.fetchall()]
        cursor.close()
        return pd.DataFrame(rows, columns=columns)
    finally:
        conn.close()


def run_write(sql, params=()):
    """Run INSERT/UPDATE/DELETE in a transaction. Returns rows affected."""
    conn = get_connection()
    try:
        cursor = conn.cursor()
        cursor.execute(sql, params)
        affected = cursor.rowcount
        conn.commit()
        cursor.close()
        return affected
    except Exception:
        conn.rollback()
        raise
    finally:
        conn.close()


def flash(kind, message):
    """Store a message to show after the page reruns."""
    st.session_state["flash"] = (kind, message)


# ---------- Sidebar ----------

st.title("📚 ULDRS")
st.caption("University Library Digital Catalog")

# Show any message saved before the last rerun
if "flash" in st.session_state:
    kind, message = st.session_state.pop("flash")
    getattr(st, kind)(message)

# ---------- KPI cards ----------
st.header("Overview")
st.caption("Live counts from the library database")

kpis = [
    ("Total Books", "SELECT COUNT(*) FROM Books;"),
    ("Total Publishers", "SELECT COUNT(*) FROM Publishers;"),
    ("Total Members", "SELECT COUNT(*) FROM Members;"),
    ("Active Loans", "SELECT COUNT(*) FROM Book_Loans WHERE Return_Date IS NULL;"),
    ("Pending Reservations", "SELECT COUNT(*) FROM Reservations WHERE Status = 'Pending';"),
    ("Overdue Loans",
     "SELECT COUNT(*) FROM Book_Loans "
     "WHERE Return_Date IS NULL AND Due_Date < CAST(GETDATE() AS DATE);"),
]

try:
    cols = st.columns(6)
    for col, (label, sql) in zip(cols, kpis):
        value = run_query(sql).iloc[0, 0]
        col.metric(label, int(value))
except Exception as e:
    st.error(f"Database error: {e}")

st.divider()

# ---------- Required sample queries ----------
st.subheader("Members with overdue loans")
try:
    df = run_query("""
        SELECT m.Full_Name AS Member, b.Title, bl.Due_Date
        FROM Book_Loans bl
        JOIN Members m ON bl.Member_ID = m.Member_ID
        JOIN Books b ON bl.Book_ID = b.Book_ID
        WHERE bl.Return_Date IS NULL AND bl.Due_Date < CAST(GETDATE() AS DATE)
        ORDER BY bl.Due_Date;
    """)
    if df.empty:
        st.info("No overdue loans.")
    else:
        st.dataframe(df, use_container_width=True, hide_index=True)
except Exception as e:
    st.error(f"Database error: {e}")

st.subheader("Publishers whose books were loaned more than 10 times")
try:
    df = run_query("""
        SELECT p.Publisher_Name AS Publisher, COUNT(bl.Loan_ID) AS Total_Loans
        FROM Publishers p
        JOIN Books b ON b.Publisher_ID = p.Publisher_ID
        JOIN Book_Loans bl ON bl.Book_ID = b.Book_ID
        GROUP BY p.Publisher_Name
        HAVING COUNT(bl.Loan_ID) > 10
        ORDER BY Total_Loans DESC;
    """)
    if df.empty:
        st.info("No publisher has more than 10 loans.")
    else:
        st.dataframe(df, use_container_width=True, hide_index=True)
except Exception as e:
    st.error(f"Database error: {e}")

st.divider()

# ---------- Books CRUD ----------
st.header("Books")

try:
    books_df = run_query("""
        SELECT b.Book_ID AS ID, b.Title, b.ISBN, b.Genre,
               b.Publication_Year AS Year, p.Publisher_Name AS Publisher
        FROM Books b
        JOIN Publishers p ON b.Publisher_ID = p.Publisher_ID
        ORDER BY b.Book_ID;
    """)
    st.dataframe(books_df, use_container_width=True, hide_index=True)

    publishers_df = run_query(
        "SELECT Publisher_ID, Publisher_Name FROM Publishers ORDER BY Publisher_Name;"
    )
except Exception as e:
    st.error(f"Database error: {e}")
    st.stop()

publisher_options = dict(zip(publishers_df["Publisher_ID"], publishers_df["Publisher_Name"]))
book_options = dict(zip(books_df["ID"], books_df["Title"]))

tab_add, tab_update, tab_delete = st.tabs(["Add", "Update", "Delete"])

with tab_add:
    with st.form("add_book"):
        title = st.text_input("Title")
        isbn = st.text_input("ISBN")
        genre = st.text_input("Genre")
        year = st.number_input("Publication year", min_value=1400, max_value=2100, value=2020)
        publisher_id = st.selectbox(
            "Publisher", options=list(publisher_options.keys()),
            format_func=lambda pid: publisher_options[pid],
        )
        if st.form_submit_button("Add book", type="primary"):
            if not title.strip() or not isbn.strip():
                st.warning("Title and ISBN are required.")
            else:
                try:
                    run_write(
                        "INSERT INTO Books (Book_ID, Title, ISBN, Genre, Publication_Year, Publisher_ID) "
                        "SELECT ISNULL(MAX(Book_ID), 0) + 1, ?, ?, ?, ?, ? FROM Books;",
                        (title.strip(), isbn.strip(), genre.strip(), int(year), int(publisher_id)),
                    )
                    flash("success", f"Book '{title.strip()}' added.")
                    st.rerun()
                except Exception as e:
                    st.error(f"Could not add book: {e}")

with tab_update:
    with st.form("update_book"):
        book_id = st.selectbox(
            "Book to update", options=list(book_options.keys()),
            format_func=lambda bid: f"{bid} - {book_options[bid]}",
        )
        new_title = st.text_input("New title (leave blank to keep current)")
        new_genre = st.text_input("New genre (leave blank to keep current)")
        if st.form_submit_button("Update book", type="primary"):
            try:
                run_write(
                    "UPDATE Books SET Title = COALESCE(NULLIF(?, ''), Title), "
                    "Genre = COALESCE(NULLIF(?, ''), Genre) WHERE Book_ID = ?;",
                    (new_title.strip(), new_genre.strip(), int(book_id)),
                )
                flash("success", "Book updated.")
                st.rerun()
            except Exception as e:
                st.error(f"Could not update book: {e}")

with tab_delete:
    with st.form("delete_book"):
        del_id = st.selectbox(
            "Book to delete", options=list(book_options.keys()),
            format_func=lambda bid: f"{bid} - {book_options[bid]}",
        )
        if st.form_submit_button("Delete book"):
            try:
                run_write("DELETE FROM Books WHERE Book_ID = ?;", (int(del_id),))
                flash("success", "Book deleted.")
                st.rerun()
            except Exception as e:
                st.error(
                    "Could not delete this book. It is probably referenced by existing "
                    f"loans or reservations (foreign key). Details: {e}"
                )