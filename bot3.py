from aiogram import Bot, Dispatcher, F
from dotenv import load_dotenv
from aiogram.types import (
    Message, CallbackQuery, ReplyKeyboardMarkup, KeyboardButton,
    InlineKeyboardButton, InlineKeyboardMarkup)
import os
import asyncio
from aiogram.fsm.state import StatesGroup, State
from aiogram.fsm.context import FSMContext
from db3 import (
    connect, create_tables, add_event_db, get_events,
    get_event_info, add_booking_db, get_my_bookings, delete_booking_db)

load_dotenv()

ADMIN_ID = 1428898589


class AddEvent(StatesGroup):
    title = State()
    description = State()
    ticket_price = State()


class BookTicket(StatesGroup):
    full_name = State()
    phone = State()


def menu_buttons(user_id):
    if user_id == ADMIN_ID:
        buttons = ReplyKeyboardMarkup(
            keyboard=[
                [KeyboardButton(text='📅 View Events'), KeyboardButton(text='🎟 My Bookings')],
                [KeyboardButton(text='➕ Add Event')]
            ],
            resize_keyboard=True
        )
    else:
        buttons = ReplyKeyboardMarkup(
            keyboard=[
                [KeyboardButton(text='📅 View Events'), KeyboardButton(text='🎟 My Bookings')]
            ],
            resize_keyboard=True
        )
    return buttons


def cancel_button():
    return ReplyKeyboardMarkup(
        keyboard=[[KeyboardButton(text='Cancel')]],
        resize_keyboard=True
    )


bot = Bot(token=os.getenv('token'))
dp = Dispatcher()


@dp.message(F.text == '/start')
async def start_bot(message: Message):
    user = message.from_user
    await message.answer(
        f'Welcome to Event Ticket Booking bot, {user.first_name}!\nYour ID: {user.id}',
        reply_markup=menu_buttons(user.id)
    )


@dp.message(F.text == 'Cancel')
async def cancel_operation(message: Message, state: FSMContext):
    await state.clear()
    user = message.from_user
    await message.answer('Canceled the operation', reply_markup=menu_buttons(user.id))




@dp.message(F.text == '➕ Add Event', F.from_user.id == ADMIN_ID)
async def add_event_start(message: Message, state: FSMContext):
    await message.answer('Please send event title:', reply_markup=cancel_button())
    await state.set_state(AddEvent.title)


@dp.message(AddEvent.title)
async def get_event_title(message: Message, state: FSMContext):
    await state.update_data(title=message.text)
    await message.answer('Please send event description:')
    await state.set_state(AddEvent.description)


@dp.message(AddEvent.description)
async def get_event_description(message: Message, state: FSMContext):
    await state.update_data(description=message.text)
    await message.answer('Please send ticket price (integer):')
    await state.set_state(AddEvent.ticket_price)


@dp.message(AddEvent.ticket_price)
async def get_event_price(message: Message, state: FSMContext):
    if not message.text.isdigit():
        await message.answer('Please enter a valid number for the price:')
        return

    data = await state.get_data()
    result = await add_event_db(data['title'], data['description'], int(message.text))
    
    if result:
        await message.answer('Event has been added to DB!', reply_markup=menu_buttons(message.from_user.id))
    else:
        await message.answer('Error: Event was not added.', reply_markup=menu_buttons(message.from_user.id))
    
    await state.clear()




@dp.message(F.text == '📅 View Events')
async def view_events(message: Message):
    events = await get_events()
    if not events:
        await message.answer('No events available at the moment.')
        return

    buttons = []
    for event in events:
        button = InlineKeyboardButton(
            text=f"{event['title']} - {event['ticket_price']} tjs",
            callback_data=f"event:{event['id']}"
        )
        buttons.append([button])

    markup = InlineKeyboardMarkup(inline_keyboard=buttons)
    await message.answer('Choose an event:', reply_markup=markup)




@dp.callback_query(F.data.startswith('event:'))
async def show_event_details(call: CallbackQuery):
    event_id = int(call.data.split(':')[-1])
    event = await get_event_info(event_id)
    
    if not event:
        await call.answer('Event not found', show_alert=True)
        return

    await call.message.delete()
    book_button = InlineKeyboardMarkup(
        inline_keyboard=[
            [InlineKeyboardButton(text='✅ Book Now', callback_data=f"book:{event['id']}")]
        ]
    )
    await call.message.answer(
        f"🎫 <b>{event['title']}</b>\n\n"
        f"📝 Description: {event['description']}\n"
        f"💰 Price: {event['ticket_price']} tjs",
        parse_mode='HTML',
        reply_markup=book_button
    )


@dp.callback_query(F.data.startswith('book:'))
async def start_booking(call: CallbackQuery, state: FSMContext):
    event_id = int(call.data.split(':')[-1])
    await state.update_data(event_id=event_id)
    
    await call.message.delete()
    await call.message.answer('Please enter your Full Name:', reply_markup=cancel_button())
    await state.set_state(BookTicket.full_name)


@dp.message(BookTicket.full_name)
async def get_booking_name(message: Message, state: FSMContext):
    await state.update_data(full_name=message.text)
    await message.answer('Please enter your Phone Number:')
    await state.set_state(BookTicket.phone)


@dp.message(BookTicket.phone)
async def get_booking_phone(message: Message, state: FSMContext):
    data = await state.get_data()
    user = message.from_user

    result = await add_booking_db(
        tg_id=user.id,
        event_id=data['event_id'],
        full_name=data['full_name'],
        phone=message.text
    )

    if result:
        await message.answer('Your ticket has been booked!', reply_markup=menu_buttons(user.id))
    else:
        await message.answer('Failed to book the ticket.', reply_markup=menu_buttons(user.id))

    await state.clear()




@dp.message(F.text == '🎟 My Bookings')
async def my_bookings_view(message: Message):
    user = message.from_user
    bookings = await get_my_bookings(user.id)

    if not bookings:
        await message.answer('You do not have any bookings yet.')
        return

    for b in bookings:
        cancel_markup = InlineKeyboardMarkup(
            inline_keyboard=[
                [InlineKeyboardButton(text='❌ Cancel', callback_data=f"cancel_booking:{b['id']}")]
            ]
        )
        await message.answer(
            f"🎫 <b>Event:</b> {b['title']}\n"
            f"👤 <b>Name:</b> {b['full_name']}\n"
            f"📞 <b>Phone:</b> {b['phone']}\n"
            f"💰 <b>Price:</b> {b['ticket_price']} tjs",
            parse_mode='HTML',
            reply_markup=cancel_markup
        )


@dp.callback_query(F.data.startswith('cancel_booking:'))
async def cancel_booking(call: CallbackQuery):
    booking_id = int(call.data.split(':')[-1])
    deleted = await delete_booking_db(booking_id)

    if deleted:
        await call.message.edit_text('❌ Booking canceled.')
    else:
        await call.answer('Error canceling booking', show_alert=True)


async def main():
    print('Started bot')
    await connect()
    await create_tables()
    await dp.start_polling(bot)


if __name__ == '__main__':
    asyncio.run(main())