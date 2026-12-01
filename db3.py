import asyncpg
import os
from dotenv import load_dotenv

load_dotenv()
conn = None


async def connect():
    global conn
    try:
        conn = await asyncpg.create_pool(
            database=os.getenv('db'),
            password=os.getenv('p'),
            user=os.getenv('u'),
            port=5432,
            host='localhost'
        )
        print('Connected to db')
    except Exception as e:
        print(e, 'didnt connect to db')


async def create_tables():
    try:
        await conn.execute("""
            CREATE TABLE IF NOT EXISTS events(
                id SERIAL PRIMARY KEY,
                title VARCHAR(255) NOT NULL,
                description TEXT,
                ticket_price INT CHECK(ticket_price >= 0)
            );
            CREATE TABLE IF NOT EXISTS bookings(
                id SERIAL PRIMARY KEY,
                tg_id BIGINT NOT NULL,
                event_id INT REFERENCES events(id) ON DELETE CASCADE,
                full_name VARCHAR(255) NOT NULL,
                phone VARCHAR(50) NOT NULL
            );
        """)
        print('Tables created successfully')
    except Exception as e:
        print(e, 'didnt create any table')


async def add_event_db(title, description, ticket_price):
    try:
        await conn.execute(
            """INSERT INTO events(title, description, ticket_price)
               VALUES($1, $2, $3)""",
            title, description, ticket_price
        )
        print('Added event to db')
        return True
    except Exception as e:
        print(e, 'didnt add event')
        return False


async def get_events():
    try:
        events = await conn.fetch("SELECT * FROM events ORDER BY id DESC")
        return events
    except Exception as e:
        print(e, 'didnt fetch events')
        return []


async def get_event_info(event_id):
    try:
        event = await conn.fetchrow("SELECT * FROM events WHERE id = $1", event_id)
        return event
    except Exception as e:
        print(e, 'didnt fetch event info')
        return None


async def add_booking_db(tg_id, event_id, full_name, phone):
    try:
        await conn.execute(
            """INSERT INTO bookings(tg_id, event_id, full_name, phone)
               VALUES($1, $2, $3, $4)""",
            tg_id, event_id, full_name, phone
        )
        print('Booking added')
        return True
    except Exception as e:
        print(e, 'didnt add booking')
        return False


async def get_my_bookings(tg_id):
    try:
        res = await conn.fetch("""
            SELECT b.id, b.full_name, b.phone, e.title, e.ticket_price
            FROM bookings AS b
            JOIN events AS e ON b.event_id = e.id
            WHERE b.tg_id = $1
            ORDER BY b.id DESC
        """, tg_id)
        return res
    except Exception as e:
        print(e, 'didnt fetch bookings')
        return []


async def delete_booking_db(booking_id):
    try:
        await conn.execute("DELETE FROM bookings WHERE id = $1", booking_id)
        print('Booking deleted')
        return True
    except Exception as e:
        print(e, 'didnt delete booking')
        return False
