from datetime import datetime
from aiogram import types
from aiogram import Router, F
from aiogram.fsm.context import FSMContext
from aiogram.fsm.state import State, StatesGroup
from aiogram.filters import CommandStart, StateFilter
from aiogram.types import ReplyKeyboardRemove

from filters.chat_types import ChatTypeFilter
from keyboards import kbd
from sqlite_db.db import add_task, add_user, cur, con, list_checker_in_db, show_tasks_by_list_id, get_list_id, \
    get_all_lists, delete_list_with_tasks, get_task_id, edit_task_in_db, delete_all_lists

private_router = Router()
private_router.message.filter(ChatTypeFilter(["private"]))

class Show(StatesGroup):
    showTasksInList = State()

class Adding(StatesGroup):
    getListName = State()
    getTaskText = State()
    getReminder = State()

class Editing(StatesGroup):
    editTask = State()
    editTaskText = State()
    editTaskDate = State()
    editTaskStatus = State()
    listEdit = State()
    deleteLists = State()

@private_router.message(CommandStart())
async def start(message: types.Message):
    add_user(message.from_user)
    await message.answer("<b>Hey. Type menu or click on menu button to see the available options.</b>", reply_markup=kbd.reply_kbd(
        "menu",
        placeholder="Write a message",
        sizes=(1,)
    ))

@private_router.message(StateFilter('*'), F.text.casefold() == "cancel")
async def cancel_msg_handler(message: types.Message, state: FSMContext):
    await message.reply("<b>Actions have been canceled!</b>")
    await universal_menu(message)
    await state.clear()


@private_router.callback_query(StateFilter('*'), F.data.casefold() == "cancel")
async def cancel_callback_handler(callback: types.CallbackQuery, state: FSMContext):
    await callback.answer("<b>Actions have been canceled!</b>")
    await universal_menu(callback)
    await state.clear()


@private_router.message(StateFilter('*'), F.text.casefold().contains("menu"))
async def menu_msg(message: types.Message, state: FSMContext):
    await state.clear()
    await universal_menu(message)


@private_router.callback_query(StateFilter('*'), F.data == "menu")
async def menu_callback(callback: types.CallbackQuery, state: types.CallbackQuery):
    await callback.answer()
    await state.clear()
    await universal_menu(callback)

async def universal_menu(target):
    if isinstance(target, types.CallbackQuery):
        msg = target.message
    else:
        msg = target
    await msg.answer("<b>Choose the action you'd like</b>", reply_markup=kbd.reply_kbd(
        "Add task",
        "Show all my lists",
        "About this bot",
        placeholder="Ready for your command",
        sizes=(2,1)
    ))

@private_router.message(StateFilter(None), F.text.lower() == "add task")
async def adding_task(message: types.Message, state:FSMContext):
    await message.answer("<b>I need some details for your task:\nList name\nTask text\nDue date</b>", reply_markup=types.ReplyKeyboardRemove())
    if list_checker_in_db(message.from_user.id):
        await message.answer("<b>Let's get started with list name.</b>")
        await adding_list_options(message)
    else:
        await adding_new_list_options(message)
    await state.set_state(Adding.getListName)

async def adding_new_list_options(message: types.Message):
    await message.answer("<b>Seems you don't have existing lists..Create new one for your tasks?</b>", reply_markup=kbd.get_callback_kbd(
        btns={"Create new one": "create",
              "Add task without creation list": "without list"
              },
        sizes=(2,)
    ))

async def adding_list_options(message: types.Message):
    await message.answer("<b>Create new one for your tasks?</b>", reply_markup=kbd.get_callback_kbd(
        btns={"Create new one": "create new list",
              "Add task without creation list": "without list",
              "Add to existing list": "exist"
              },
        sizes=(2,)
    ))

@private_router.callback_query(Adding.getListName, F.data.lower() == "exist")
async def add_task_to_current_list(callback: types.CallbackQuery):
    await callback.answer()
    data = get_all_lists(callback.from_user.id)
    if data:
        btns = {}
        for i in range(len(data)):
            btns[data[i][0]] = data[i][0]
        await callback.message.answer("<b>OK!</b>", reply_markup=ReplyKeyboardRemove())
        await callback.message.answer("<b>Choose your list which you want to add your task to:</b>", reply_markup=kbd.get_callback_kbd(
        btns=btns,
        sizes=(2,)
        ))

@private_router.callback_query(Adding.getListName, F.data.lower() == "create new list")
async def adding_list_name(callback: types.CallbackQuery):
    await callback.answer()
    await callback.message.answer("<b>Write list name</b>", reply_markup=types.ReplyKeyboardRemove())

@private_router.callback_query(Adding.getListName, F.data.lower() == "without list")
async def without_list(callback: types.CallbackQuery, state: FSMContext):
    await callback.answer()
    list_id = get_list_id("NoNameList", callback.from_user.id)
    if not list_id:
        cur.execute("INSERT INTO lists (user_id, list_name) VALUES (?, ?)", (callback.from_user.id, "NoNameList"))
        list_id = cur.lastrowid
    await state.update_data(list_id=list_id)
    con.commit()
    await callback.message.answer("<b>Write task description\nExample: Buy milk</b>")
    await state.set_state(Adding.getTaskText)

@private_router.callback_query(Adding.getListName, F.data)
async def current_list(callback: types.CallbackQuery, state: FSMContext):
    await callback.answer()
    await state.update_data(list_name=callback.data)
    await state.update_data(list_id=get_list_id(list_name=callback.data, user_id=callback.from_user.id))
    await callback.message.answer(f"<b>Chosen list: <i>{callback.data}</i>\nWrite description of the task</b>", reply_markup=ReplyKeyboardRemove())
    await state.set_state(Adding.getTaskText)

@private_router.message(Adding.getListName, F.text)
async def input_list_name(message: types.Message, state: FSMContext):
    list_name = message.text
    await state.update_data(list_name=list_name)
    list_id = get_list_id(list_name, message.from_user.id)
    if list_id:
        await message.answer("<b>List with such a name already exists. I will add next your tasks to this list.</b>")
    else:
        cur.execute("INSERT INTO lists (user_id, list_name) VALUES (?, ?)", (message.from_user.id, list_name))
        list_id = cur.lastrowid
    con.commit()
    await state.update_data(list_id=list_id)
    await message.answer("<b>Write task description\nExample: Buy milk</b>")
    await state.set_state(Adding.getTaskText)

@private_router.message(Adding.getTaskText, F.text)
async def adding_task_text(message: types.Message, state: FSMContext):
    task_text = message.text
    await state.update_data(task_text=task_text)
    await message.answer(f"<b>When I should remind you? Format - YYYY-MM-DD HH:MM\nExample: {datetime.today().strftime("%Y-%m-%d %H:%M")}</b>")
    await state.set_state(Adding.getReminder)

@private_router.message(Adding.getReminder, F.text.lower())
async def adding_reminder(message: types.Message, state: FSMContext):
    due_date_str = await adding_reminder_options(message, message.text)
    if not due_date_str:
        return
    user_data = await state.update_data(due_date=due_date_str)
    add_task(user_data.get("list_id"), user_data.get("task_text"), due_date_str)
    await message.answer(f"<b>✅ Task added to <i>{user_data.get("list_name")}</i>\nI'll remind you <i>{due_date_str}</i></b>")
    await state.clear()
    await menu_msg(message, state)

async def adding_reminder_options(target, due_date_input) -> str | None:
    try:
        due_date_obj = datetime.strptime(due_date_input, "%Y-%m-%d %H:%M")
    except ValueError:
        await target.answer("<b>❌ Wrong date format! Please use YYYY-MM-DD HH:MM</b>")
        return None
    due_date_str = due_date_obj.strftime("%Y-%m-%d %H:%M:%S")
    return due_date_str

@private_router.callback_query(StateFilter('*'), F.data.casefold() == "back to lists")
async def show_all_my_lists_callback_handler(callback: types.CallbackQuery, state: FSMContext):
    await callback.answer()
    await show_all_lists_options(callback, state)

async def show_all_lists_options(target, state: FSMContext):
    data = get_all_lists(target.from_user.id)
    if isinstance(target, types.CallbackQuery):
        msg = target.message
    else:
        msg = target

    print(data, await state.get_state())
    btns = {}
    if data:
        for i in range(len(data)):
            btns[data[i][0]] = data[i][0]
        btns.update({"Menu": "menu", "Edit lists": "edit lists", "Delete all my lists": "delete all lists"})
        await msg.answer("<b>OK!</b>",reply_markup=ReplyKeyboardRemove())
        await msg.answer(f"<b>Your lists:</b>", reply_markup=kbd.get_callback_kbd(
            btns=btns,
            sizes=(2,)
        ))
    else:
        await adding_new_list_options(msg)
        await state.set_state(Adding.getListName)
        return
    con.commit()
    await state.set_state(Show.showTasksInList)

@private_router.message(StateFilter('*'), F.text.lower() == "show all my lists")
async def show_all_my_lists_msg_handler(message: types.Message, state: FSMContext):
    await show_all_lists_options(message, state)

@private_router.callback_query(Show.showTasksInList, F.data.casefold() == "edit tasks")
async def select_task_to_edit(callback: types.CallbackQuery, state: FSMContext):
    await callback.answer()
    tasks_in_list = await state.get_data()
    await callback.message.answer(f"<b>Available tasks to edit:\n{"\n".join(tasks_in_list.get("tasks_in_list"))}\nType number of task, For example: 1.</b>")
    await state.set_state(Editing.editTask)

@private_router.callback_query(Show.showTasksInList, F.data == "delete list")
async def delete_list(callback: types.CallbackQuery, state: FSMContext):
    await callback.answer()
    data = await state.get_data()
    delete_list_with_tasks(data.get("list_id"))
    await callback.message.answer(f"<b>List and tasks in it have been successfully deleted.</b>")
    await universal_menu(callback)
    await state.clear()

@private_router.callback_query(StateFilter('*'), F.data.casefold() == "delete all lists")
async def delete_all_lists_handler(callback: types.CallbackQuery, state: FSMContext):
    await callback.answer()
    await callback.message.answer("<b>Are you sure you want to delete all of your lists?\nWrite <i>Yes</i> or <i>No</i></b>")
    await state.set_state(Editing.deleteLists)

@private_router.callback_query(Editing.editTask, F.data.casefold() == "back to tasks")
async def back_to_tasks(callback: types.CallbackQuery, state: FSMContext):
    await callback.answer()
    await state.set_state(Show.showTasksInList)
    data = await state.get_data()
    list_name = data.get("list_name")
    await tasks_in_list_options(callback, state, list_name)


@private_router.callback_query(Show.showTasksInList, F.data)
async def show_tasks_in_list(callback: types.CallbackQuery, state: FSMContext):
    await callback.answer()
    list_name = callback.data
    await tasks_in_list_options(callback, state, list_name)

async def tasks_in_list_options(callback: types.CallbackQuery, state: FSMContext, list_name):

    tasks = show_tasks_by_list_id(list_name, callback.from_user.id)[1]
    print("show tasks in list handler",tasks)
    await state.update_data(tasks_in_list=tasks, list_name=list_name)
    list_id  = get_list_id(list_name, callback.from_user.id)
    data = await state.update_data(list_id=list_id)
    await callback.message.answer(f"<b>Your tasks in the list <i>{data.get("list_name")}</i>:\n{show_tasks_by_list_id(data.get("list_name"), callback.from_user.id)[0]}</b>", reply_markup=kbd.get_callback_kbd(
            btns={
                "Edit tasks": "edit tasks",
                "Back to lists": "back to lists",
                "Delete this list": "delete list"
                  },
            sizes=(2,)
        ))

@private_router.message(Editing.editTask, F.text)
async def edit_task(message: types.Message, state: FSMContext):
    task_number = message.text
    data = await state.get_data()
    tasks = data.get("tasks_in_list")
    match = next((s for s in tasks if s.startswith(task_number + ":")), None)
    if not match:
        await message.answer("<b>❌ No such task number found. Try again.</b>")
        return

    import re

    text_match = re.search(r": (.+?) (?:✅|🕓)", match)
    old_text = text_match.group(1) if text_match else None
    await state.update_data(old_text=old_text)
    await message.answer(f"<b>You've chosen to edit <i>{" ".join(match)}</i>.\nWhat do you want to edit?</b>")
    await edit_task_call_kbd(message)

async def edit_task_call_kbd(target):
    if isinstance(target, types.CallbackQuery):
        msg = target.message
    else:
        msg = target
    await msg.answer(f"<b>Choose the action to edit:</b>", reply_markup=kbd.get_callback_kbd(
        btns={
            "Description": "description",
            "Due date": "due date",
            "Is done": "is done",
            "Back to my tasks": "back to tasks"
        },
        sizes=(2,2)
    ))

@private_router.callback_query(Editing.editTask, F.data.casefold() == "description")
async def edit_task_description_handler(callback: types.CallbackQuery, state: FSMContext):
    await callback.answer()
    await callback.message.answer("<b>Write task description</b>")
    await state.set_state(Editing.editTaskText)

@private_router.message(Editing.editTaskText, F.text)
async def editing_task_description(message: types.Message, state: FSMContext):
    new_description = message.text
    data = await state.get_data()
    if not data.get("task_id"):
        task_id = get_task_id(data.get("list_id"), data.get("old_text"))
    else:
        task_id = data.get("task_id")
    await state.update_data(task_id=task_id, description=new_description)
    edit_task_in_db(task_id, new_text=new_description)
    await message.answer(f"<b>Task's description has been updated successfully!</b>")
    await edit_task_call_kbd(message)
    await state.set_state(Editing.editTask)

@private_router.callback_query(Editing.editTask, F.data.casefold() == "due date")
async def edit_task_due_date_handler(callback: types.CallbackQuery, state: FSMContext):
    await callback.answer()
    await callback.message.answer(f"<b>Write the new due date. Format - YYYY-MM-DD HH:MM\nExample: {datetime.today().strftime("%Y-%m-%d %H:%M")}</b>")
    await state.set_state(Editing.editTaskDate)

@private_router.message(Editing.editTaskDate, F.text)
async def editing_task_due_date(message: types.Message, state: FSMContext):
    due_date_str = await adding_reminder_options(message, message.text)
    if not due_date_str:
        return
    data = await state.update_data(due_date=due_date_str)
    if not data.get("task_id"):
        task_id = get_task_id(data.get("list_id"), data.get("old_text"))
    else:
        task_id = data.get("task_id")
    edit_task_in_db(task_id, new_due_date=due_date_str)
    await message.answer(f"<b>✅ Task's due date has been edited successfully.\nI'll remind you <i>{due_date_str}</i></b>")
    await edit_task_call_kbd(message)
    await state.set_state(Editing.editTask)

@private_router.callback_query(Editing.editTask, F.data.casefold() == "is done")
async def edit_task_status(callback: types.CallbackQuery, state: FSMContext):
    await callback.answer()
    await callback.message.answer(f"<b>Is current task performed?</b>", reply_markup=kbd.get_callback_kbd(
        btns={
            "✅": "1",
            "🕓": "0"
        },
        sizes=(1,1)
    ))
    await state.set_state(Editing.editTaskStatus)

@private_router.callback_query(Editing.editTaskStatus, F.data)
async def editing_task_status(callback: types.CallbackQuery, state: FSMContext):
    await callback.answer()
    is_done = int(callback.data)
    data = await state.update_data(is_done=is_done)
    if not data.get("task_id"):
        task_id = get_task_id(data.get("list_id"), data.get("old_text"))
    else:
        task_id = data.get("task_id")
    edit_task_in_db(task_id, is_done=is_done)
    await callback.message.answer("<b>Task's status has been updated successfully.</b>")
    await edit_task_call_kbd()
    await state.set_state(Editing.editTask)

@private_router.message(Editing.deleteLists, F.text)
async def deletion_lists(message: types.Message, state: FSMContext):
    if message.text.casefold() == "yes":
        delete_all_lists(message.from_user.id)
        await message.answer("<b>Your lists have been deleted successfully.</b>")
    else:
        await message.answer("<b>Actions have been cancelled.</b>")
        await state.clear()
        await show_all_my_lists_msg_handler(message, state)