"""
Telegram Handler. The code is all in one.
For more details, e.g. command prompts, please refer to README.md
"""

# ----- standard libaries -----
import asyncio  # asynchronous programming
import datetime  # timestamps, formatting dates, logs, etc.
import re  # regular expressions > for parsing
import textwrap  # formats long text, e.g. wrapping
import json  # config.json
import os  # communicates with the operating system
import random  # random delays
from time import sleep  # output delays
import traceback  # error traceback
import pytz
# ----- third party libraries -----
from telethon import TelegramClient  # Telethon core
from telethon.errors import SessionPasswordNeededError  # pinpoints login errors
from telethon.errors import UserAlreadyParticipantError, FloodWaitError
from telethon.tl.functions.messages import ImportChatInviteRequest, GetMessageReadParticipantsRequest
from telethon.tl.functions.channels import JoinChannelRequest
from telethon.tl.functions.channels import GetParticipantsRequest
from telethon.tl.types import ChannelParticipantsAdmins
from telethon import functions, types
from telethon.tl.functions.messages import SendReactionRequest
from telethon.tl.types import ReactionEmoji
from telethon.tl.types import InputPeerEmpty
from telethon.tl.functions.messages import GetHistoryRequest
from telethon.tl.functions.messages import SendReactionRequest
from telethon.tl.types import InputPeerChannel, ReactionEmoji

# ===== Start & End =====

# for a neater interface


def program_start():
    print("\n" + "💨"*40 + "\n")


def program_end():
    print("\n" + "🍁"*40 + "\n")


def unexpected_error():
    """
    A message for contact details in case of bugs/errors.
    """
    print("\n❗" + "💬"*5)
    print("Message From Author:")
    sleep(1)
    print("Apologies for the error; it seems that there are bugs I have yet to handle.")
    sleep(0.5)
    print("Kindly report it at:")
    sleep(0.5)
    print(f"""
    - GitHub >> https://github.com/Nut2026/reponame/issues
    """)
    sleep(0.2)
    print("Do attach a complete copy of the traceback, thank you!")
    print("I've tried to sanitise the directories, but in case some leaks, please don't hesitate to redact it.")
    sleep(0.1)
    print("We will be in touch shortly; I appreciate your time and patience.")
    print("\n- Nuzealous")
    print("💬"*5 + " ❗\n")


# ===== Config(uration) =====
BASE_DIR = os.path.dirname(os.path.abspath(__file__))
CONFIG_FILE = os.path.join(BASE_DIR, "config.json")
SESSION_NAME = os.path.join(BASE_DIR, "userbot_session")
# to save files in the same folder ^
DELAY = 1.5
last_sent_message = None  # global variable; tracks bot's last sent message


def start_load_config():
    """
    Load configuration from a JSON file.
    If the file does not exist, prompt user for details and saves them.
    """
    if os.path.exists(CONFIG_FILE):
        try:
            with open(CONFIG_FILE, "r") as f:
                config = json.load(f)
                print("Welcome back!")
                print("\n")
        except Exception:
            print(f"⚠️ Failed to read API details. Please re-insert them.\n")
            config = prompt_and_save_config()
    else:
        print("Welcome!\n")
        config = prompt_and_save_config()

    if "noti_setting" not in config:
        config["noti_setting"] = True
        save_config(config)

    return config


def prompt_and_save_config():
    """
    Prompts the user for their API credentials and saves them to config.json.
    """
    print("Please enter your Telegram API details. You may get them at https://my.telegram.org\n")
    while True:
        try:
            api_id = int(input("1. Enter your API ID: ").strip())
            if not (-2147483648 <= api_id <= 2147483647):
                raise ValueError("API ID out of valid range")
            break
        except ValueError:
            print("❗ API ID must be a valid 32-bit number. Please try again.")
    api_hash = input("2. Enter your API Hash: ").strip()
    print("\n")
    config = {
        "_comment": "ALERT: This file stores your userbot's customisations. Do not edit manually!",
        "api_id": api_id,
        "api_hash": api_hash,
        "noti_setting": True
    }
    with open(CONFIG_FILE, "w") as f:
        json.dump(config, f, indent=4)
    return config


async def start_client(api_id, api_hash):
    """
    Tries to start the Telegram client with validation.
    """
    client = TelegramClient(SESSION_NAME, api_id, api_hash)
    while True:
        try:
            await client.start()
            return client
        except SessionPasswordNeededError:  # "never seen", yet keep for headless etc.
            print("Your account has two-factor authentication enabled.")
            password = input("Enter your Telegram password: ").strip()
            await client.sign_in(password=password)
            print("2FA verification successful.")
            return client
        except Exception:
            print("❌ Login failed. Please check your API ID, API Hash, and network.\n")
            if os.path.exists(CONFIG_FILE):
                os.remove(CONFIG_FILE)

        config = prompt_and_save_config()
        api_id = config["api_id"]
        api_hash = config["api_hash"]


def load_config():
    """
    Loads config from config.json
    """
    if os.path.exists(CONFIG_FILE):
        with open(CONFIG_FILE, "r") as f:
            return json.load(f)


def save_config(config):
    """
    Saves config to config.json
    """
    with open(CONFIG_FILE, "w") as f:
        json.dump(config, f, indent=4)


async def select_groups(client, config):
    """
    Prints a list of all groups, and prompts the user to select groups to monitor.
    Stores selection in config['selected_groups'] as list of IDs.
    """
    dialogs = await client.get_dialogs()
    groups = [d for d in dialogs if d.is_group or d.is_channel]
    if not groups:
        print("🔲  No groups/channels found for your account.")
        return []
    saved = config.get("selected_groups", [])
    # checks whether to keep previous group selections or re-choose
    if saved:
        saved_groups = [g for g in groups if g.id in saved]
        saved_names = [g.name for g in saved_groups]
        while True:
            names_str = ", ".join(saved_names)
            prompt = f"Continue with previous channels/groups -- {names_str}? (Y/N):"
            prompt = textwrap.fill(prompt, width=70) + " "
            choice = input(prompt).strip().lower()
            if choice in ("y", "yes"):
                print("\nCurrent active groups (use these as group labels):")
                for index, name in enumerate(saved_names):
                    print(f"""{index+1}. {name}""")
                return saved
            elif choice in ("n", "no"):
                break
            else:
                print("❗ Please answer 'Y' or 'N'.")

    print("\nSelect channel/groups to monitor (comma-separated numbers):")
    for i, g in enumerate(groups):
        print(f"{i + 1}. {g.name}")
    while True:
        selected_input = input("Enter group numbers: ").strip()
        if not selected_input:
            print("❗ Please enter at least one number.")
            continue
        indexes = []
        invalid = False
        for x in selected_input.split(","):
            x = x.strip()
            if not x.isdigit():
                invalid = True
                break
            idx = int(x) - 1
            if idx < 0 or idx >= len(groups):
                invalid = True
                break
            indexes.append(idx)
        if invalid or not indexes:
            print(
                "❗ Invalid input. Enter valid comma-separated numbers corresponding to groups.")
            continue
        selected_ids = [groups[i].id for i in indexes]
        config["selected_groups"] = selected_ids
        save_config(config)
        selected_names = [groups[i].name for i in indexes]
        print("\nCurrent active groups (use these as group labels):")
        for index, name in enumerate(selected_names):
            print(f"{index+1}. {name}")
        return selected_ids

# ===== Telegram Login =====


async def start_client(api_id, api_hash):
    """
    Starts the Telegram client
    """
    client = TelegramClient(SESSION_NAME, api_id, api_hash)
    while True:
        try:
            await client.start()
            return client
        except SessionPasswordNeededError:
            password = input(
                "Your account has 2FA enabled. Enter password: ").strip()
            await client.sign_in(password=password)
            return client
        except Exception as e:
            print(f"❌ Failed to start client: {e}")
            config = load_config()
            api_id = int(input("Re-enter API ID: "))
            api_hash = input("Re-enter API Hash: ")
            config.update({"api_id": api_id, "api_hash": api_hash})
            save_config(config)

# ===== Main =====


async def main():
    global last_sent_message
    config = load_config()

    if not config.get("api_id") or not config.get("api_hash"):
        while True:
            try:
                api_id = int(input("Enter your API ID: ").strip())
                api_hash = input("Enter your API Hash: ").strip()
                config["api_id"] = api_id
                config["api_hash"] = api_hash
                save_config(config)
                break
            except ValueError:
                print("❗ API ID must be a number.")
    client = await start_client(config["api_id"], config["api_hash"])
    async with client:
        me = await client.get_me()
        username = f"@{me.username}" if me.username else "(no username set)"
        print(f"\nLogged in as -- Name: {me.first_name}, Username: {username}")
        print("\n✅ Userbot started successfully. Press Ctrl+C to terminate userbot.\n")
        # group selection process
        selected_ids = await select_groups(client, config)
        dialogs = await client.get_dialogs()
        selected_groups = [d for d in dialogs if d.id in selected_ids]

        # helper functions
        async def _print_history(group, history, wrap_width=60, my_id=None, my_name="", my_last_name="", my_username=""):
            # reverse to print oldest > newest
            history = list(reversed(history))

            total = len(history)
            for idx, m in enumerate(history):
                number_label = f"({total - idx})"

                if m.sender_id:
                    try:
                        sender = await client.get_entity(m.sender_id)
                        name = getattr(sender, 'first_name', str(m.sender_id))
                        username = getattr(sender, 'username', None)
                        sender_label = f"{name}, @{username}" if username else f"{name}, (username not set)"
                    except Exception:
                        sender_label = str(m.sender_id) + " (username not set)"
                else:
                    sender_label = "Unknown, (username not set)"

                local_time = m.date.astimezone().strftime("%Y-%m-%d %H:%M:%S")

                msg_text = m.message if m.message else "*non text*"
                wrapped_text = textwrap.fill(msg_text, width=wrap_width)

                reaction_info = ""
                if getattr(m, "reactions", None) and m.reactions.results:
                    reactions = [
                        f"{getattr(r.reaction, 'emoticon', str(r.reaction))} x{r.count}"
                        for r in m.reactions.results
                    ]
                    reaction_info = " | Reactions: " + ", ".join(reactions)

                reply_info = ""
                reply_to_me = False
                if m.is_reply:
                    try:
                        replied = await m.get_reply_message()
                        if replied and replied.sender_id:
                            try:
                                replied_sender = await client.get_entity(replied.sender_id)
                                replied_name = getattr(replied_sender, 'first_name', str(replied.sender_id))
                                reply_info = f" | reply to {replied_name}"
                                if replied.sender_id == my_id:
                                    reply_to_me = True
                            except Exception:
                                reply_info = " | reply to Unknown"
                    except Exception:
                        pass

                star_label = ""
                text_lower = msg_text.lower() if msg_text else ""
                mentioned_by_text = (
                    (my_name and my_name in text_lower) or
                    (my_last_name and my_last_name in text_lower) or
                    (my_username and my_username in text_lower) or
                    (my_id and str(my_id) in text_lower)
                )
                if mentioned_by_text or reply_to_me:
                    star_label = "⭐ "

                print(
                    f"{star_label}{number_label} [{local_time}] {sender_label}:{reaction_info}{reply_info}\n{wrapped_text}\n"
                )

        async def _print_single_message(group, m, wrap_width=60, my_id=None, my_name="", my_last_name="", my_username=""):
            # wrapper to print one message using shared formatting
            await _print_history(group, [m], wrap_width, my_id, my_name, my_last_name, my_username)

        async def copy_messages(group, limit=10, wrap_width=60):
            history = await client.get_messages(group, limit=limit)
            me = await client.get_me()
            my_id = me.id
            my_name = (me.first_name or "").lower()
            my_last_name = (me.last_name or "").lower()
            my_username = (me.username or "").lower()
            await _print_history(group, history, wrap_width, my_id, my_name, my_last_name, my_username)

        async def mentions_messages(group, limit=10, wrap_width=60):

            me = await client.get_me()
            my_id = me.id
            my_name = (me.first_name or "").lower()
            my_last_name = (me.last_name or "").lower()
            my_username = (me.username or "").lower()
            mention_candidates = []
            async for m in client.iter_messages(group, limit=1000):
                if m is None:
                    continue

                is_reply_to_me = False
                if m.is_reply:
                    try:
                        replied = await m.get_reply_message()
                        if replied and replied.sender_id == my_id:
                            is_reply_to_me = True
                    except Exception:
                        is_reply_to_me = False

                text_lower = (m.message or "").lower()
                has_self_text = (
                    (my_name and my_name in text_lower) or
                    (my_last_name and my_last_name in text_lower) or
                    (my_username and my_username in text_lower) or
                    (my_id and str(my_id) in text_lower)
                )
                if is_reply_to_me or has_self_text:
                    mention_candidates.append(m)
                    if len(mention_candidates) >= limit:
                        break
            if not mention_candidates:
                print(f"⚠️ No mention-like messages found in {group.name}.")
                return
            await _print_history(group, mention_candidates, wrap_width, my_id, my_name, my_last_name, my_username)

        async def link_message(group, content):
            """
            O(1) message search using index. Fetches messages into dict, then looks up matches.
            """
            me = await client.get_me()
            my_id = me.id
            my_name = (me.first_name or "").lower()
            my_last_name = (me.last_name or "").lower()
            my_username = (me.username or "").lower()
            

            group_name = group.name if hasattr(group, 'name') else getattr(group, 'title', 'Unknown')
            group_entity = group.entity if hasattr(group, 'entity') else group
            group_id = group.id if hasattr(group, 'id') else group_entity.id

            print("Indexing messages...")
            message_index = {}
            content_lower = content.lower()
            
            async for m in client.iter_messages(group, limit=5000):
                if m.message:
                    message_index[m.id] = m

                    msg_lower = m.message.lower()
                    if content_lower in msg_lower:
                        if content_lower not in message_index:
                            message_index[('match', content_lower)] = []
                        message_index[('match', content_lower)].append(m.id)
            
            # O(1) lookup; O(1)'s crucial; O(1) everywhere
            match_key = ('match', content_lower)
            if match_key not in message_index:
                print(f"No message containing '{content}' found in {group_name}.")
                return
            
            for msg_id in message_index[match_key]:
                m = message_index[msg_id]
                await _print_single_message(group, m, wrap_width=60, my_id=my_id, my_name=my_name, my_last_name=my_last_name, my_username=my_username)
                
                while True:
                    choice = input("Is this the message? (y/n/c): ").strip().lower()

                    choice_handlers = {
                        'y': 'confirm',
                        'yes': 'confirm',
                        'n': 'next',
                        'no': 'next',
                        'c': 'cancel',
                        'cancel': 'cancel'
                    }
                    
                    action = choice_handlers.get(choice)
                    
                    if action == 'confirm':

                        group_username = getattr(group_entity, 'username', None)
                        if group_username:
                            link = f"https://t.me/{group_username}/{m.id}"
                        else:
                            chat_id = abs(group_id)
                            if str(chat_id).startswith('100'):
                                chat_id_str = str(chat_id)[3:]
                            else:
                                chat_id_str = str(chat_id)
                            link = f"https://t.me/c/{chat_id_str}/{m.id}"
                        print(f"Message link: {link}")
                        return
                    elif action == 'next':
                        break
                    elif action == 'cancel':
                        print("Cancelled.")
                        return
                    else:
                        print("Please answer Y, N, or Cancel.")


        async def get_last_message(selected_groups, count=1):
            """
            Returns the last `count` messages across all selected_groups, sorted newest first.
            Returns a list of (group, message) tuples.
            """
            messages = []
            for group in selected_groups:
                async for msg in client.iter_messages(group, limit=count):
                    messages.append((group, msg))

            messages.sort(key=lambda item: item[1].date, reverse=True)
            return messages


        async def execute_command(command: str):
            global last_sent_message
            command = command.strip()
            
            # <copy1>10  (copies last 10 messages from Group 1)
            copy_match = re.match(r"<copy(\d+)>(\d*)", command)
            if copy_match:
                grp_idx = int(copy_match.group(1)) - 1  # group index, 0-based
                num_msgs = int(copy_match.group(2)) if copy_match.group(
                    2) else 10  # default 10 messages
                if 0 <= grp_idx < len(selected_groups):
                    await copy_messages(selected_groups[grp_idx], num_msgs)
                    print(
                        f"✅ Copied last {num_msgs} messages from {selected_groups[grp_idx].name}")
                else:
                    print("❗ Invalid group number. Please try a different number.")
                return

            # <mentions1>10  (shows last 10 mention-like messages in Group 1)
            mentions_match = re.match(r"<mentions(\d+)>(\d*)", command)
            if mentions_match:
                grp_idx = int(mentions_match.group(1)) - 1
                num_msgs = int(mentions_match.group(2)) if mentions_match.group(2) else 10
                if 0 <= grp_idx < len(selected_groups):
                    await mentions_messages(selected_groups[grp_idx], num_msgs)
                    print(
                        f"✅ Displayed last {num_msgs} mention-like messages from {selected_groups[grp_idx].name}")
                else:
                    print("❗ Invalid group number. Please try a different number.")
                return

            # <search>?contain_content? (search across groups interactively with detailed output)
            search_match = re.match(r"<search>\?(.*?)\?", command)
            if search_match:
                search_text = search_match.group(1).strip()
                if not search_text:
                    print("❗ Search term cannot be empty.")
                    return
                me = await client.get_me()
                my_id = me.id
                my_name = (me.first_name or "").lower()
                my_last_name = (me.last_name or "").lower()
                my_username = (me.username or "").lower()
                search_text_lower = search_text.lower()
                found = False
                
                for group in selected_groups:
                    group_name = group.name if hasattr(group, 'name') else getattr(group, 'title', 'Unknown')
                    group_id = group.id if hasattr(group, 'id') else None
                    group_label = next((i + 1 for i, g in enumerate(selected_groups) if getattr(g, 'id', None) == group_id), None)
                    
                    msg_position = 0
                    async for msg in client.iter_messages(group, limit=5000):
                        msg_position += 1
                        if search_text_lower in (msg.message or "").lower():
                            found = True
                            print(f"\n🔍 Found in: {group_name} [Group {group_label}, ID: {group_id}]")
                            print(f"Message position: #{msg_position} from this group")
                            await _print_single_message(group, msg, 60, my_id, my_name, my_last_name, my_username)
                            answer = input("Continue searching? (y/n): ").strip().lower()
                            if answer == "n":
                                print("✅ Search ended by user.")
                                return
                            # if y, continue
                if not found:
                    print(f"⚠️ No messages found containing '{search_text}'")
                return

            # <linkG1>message_content (find message link by content in Group 1)
            link_match = re.match(r"<link(\d+)>\?(.*?)\?", command)
            if link_match:
                grp_idx = int(link_match.group(1)) - 1
                content = link_match.group(2).strip()
                if 0 <= grp_idx < len(selected_groups):
                    await link_message(selected_groups[grp_idx], content)
                else:
                    print("❗ Invalid group number. Please try a different number.")
                return

            # <send1>Message
            send_match = re.match(r"<send(\d+)>(.+)", command)
            if send_match:
                grp_idx = int(send_match.group(1)) - 1
                msg = send_match.group(2).strip()
                msg = msg.replace('\\n', '\n')
                if 0 <= grp_idx < len(selected_groups):
                    if msg.startswith('x !'):
                        sent_msg = await client.send_message(selected_groups[grp_idx], msg)
                        await asyncio.sleep(2)
                        await client.delete_messages(selected_groups[grp_idx], sent_msg.id)
                        print(f"✅ Sent and auto-deleted message to {selected_groups[grp_idx].name}")
                    else:
                        last_sent_message = await client.send_message(selected_groups[grp_idx], msg)
                        print(f"✅ Message sent to {selected_groups[grp_idx].name}")
                        await asyncio.sleep(DELAY)
                else:
                    print("❗ Invalid group number. Please try a different number.")
                return
            

            async def _join_and_sent_test(trigger_arg, send_text, schedule_batch=False, send_test=True):
                group_arg = trigger_arg.strip()
                if group_arg.startswith("@"):
                    group_arg = group_arg[1:]
                if not group_arg:
                    print("❗ Group username/link is required.")
                    return

                try:
                    entity = None

                    if "joinchat" in group_arg or "/+" in group_arg or "t.me" in group_arg:
                        invite_link = group_arg
                        if not invite_link.startswith("http"):
                            invite_link = f"https://t.me/{invite_link}" if "t.me" not in invite_link else invite_link
                        if "joinchat" in invite_link or "/+" in invite_link:
                            hash_part = invite_link.split("/")[-1].replace("+", "")
                            try:
                                result = await client(ImportChatInviteRequest(hash_part))
                            except UserAlreadyParticipantError:
                                entity = await client.get_entity(invite_link)
                            else:
                                if result.chats:
                                    entity = result.chats[0]
                                else:
                                    raise Exception("No chat returned from invite")
                        else:
                            entity = await client.get_entity(invite_link)
                            await client(JoinChannelRequest(entity))
                    else:
                        # username/group name
                        if group_arg.isdigit():
                            entity = await client.get_entity(int(group_arg))
                        else:
                            entity = await client.get_entity(group_arg)
                        try:
                            await client(JoinChannelRequest(entity))
                        except UserAlreadyParticipantError:
                            pass

                    if not entity:
                        raise Exception("Could not resolve group")

                    if not any(g.id == entity.id for g in selected_groups):
                        selected_groups.append(entity)

                    if send_test:
                        await client.send_message(entity, send_text, silent=True)

                    if schedule_batch:
                        now_utc = datetime.datetime.now(datetime.timezone.utc)

                        schedule_offsets = [1, 2, 3, 4, 10]

                        texts = [
                            "Testing Phase 1",
                            "Testing Phase 2",
                            "Testing Phase 3",
                            "Testing Phase 4",
                            "Testing Phase X"
                        ]

                        for text, offset_min in zip(texts, schedule_offsets):
                            scheduled_time = now_utc + datetime.timedelta(minutes=offset_min)

                            await client.send_message(
                                entity,
                                text,
                                silent=True,
                                schedule=scheduled_time
                            )

                    status_msg = []
                    status_msg.append(f"✅ Joined {entity.title or entity.username or group_arg}")
                    if send_test:
                        status_msg.append("sent test message")
                    if schedule_batch:
                        status_msg.append("scheduled followups")
                    print(" and ".join(status_msg) + ".")
                except FloodWaitError as e:
                    print(f"⚠️ Flood wait: wait for {e.seconds} seconds before retrying.")
                except Exception as e:
                    print(f"❌ Failed to join/send: {e}")

            joinc_match = re.match(r"<joinc>\s*(.+)", command)
            if joinc_match:
                await _join_and_sent_test(joinc_match.group(1), "Test Successful!", schedule_batch=False, send_test=True)
                return

            joincs_match = re.match(r"<joincs>\s*(.+)", command)
            if joincs_match:
                await _join_and_sent_test(joincs_match.group(1), "Test Successful!", schedule_batch=True, send_test=False)
                return

            join_match = re.match(r"<join>(.+)", command)
            if join_match:
                invite_link = join_match.group(1).strip()
                try:
                    entity = None

                    if "joinchat" in invite_link or "/+" in invite_link:
                        hash_part = invite_link.split("/")[-1].replace("+", "")
                        try:
                            result = await client(ImportChatInviteRequest(hash_part))
                        except UserAlreadyParticipantError:
                            entity = await client.get_entity(invite_link)
                        else:
                            if result.chats:
                                entity = result.chats[0]
                            else:
                                raise Exception("No chat returned from invite")
                    else:
                        entity = await client.get_entity(invite_link)
                        await client(JoinChannelRequest(entity))
                    if entity:
                        already_added = any(g.id == entity.id for g in selected_groups)
                        if already_added:
                            print(f"ℹ️ Already in selected group list: {entity.title}")
                        else:
                            selected_groups.append(entity)
                            print(f"✅ Joined and added to selected group list: {entity.title}")
                except FloodWaitError as e:
                    print(f"⚠️ Flood wait: wait for {e.seconds} seconds before retrying.")
                except Exception as e:
                    print(f"❌ Failed to join group: {e}")
                return

            leave_match = re.match(r"<leave>(.+)", command)
            if leave_match:
                leave_link = leave_match.group(1).strip()
                try:
                    entity = await client.get_entity(leave_link)
                    await client(functions.channels.LeaveChannelRequest(channel=entity))
                    removed = False
                    for g in list(selected_groups):
                        if g.id == entity.id:
                            selected_groups.remove(g)
                            removed = True
                            break
                    if removed:
                        print(f"✅ Left {entity.title} and removed from selected group list.")
                    else:
                        print(f"✅ Left {entity.title}. It was not in selected groups.")
                except Exception as e:
                    print(f"❌ Failed to leave group: {e}")
                return
            
            details_match = re.match(r"<details(\d+)>\s*(\d+)", command.strip())

            if details_match:

                grp_idx = int(details_match.group(1)) - 1
                nth_last = int(details_match.group(2))

                if not (0 <= grp_idx < len(selected_groups)):
                    print("❌ Invalid group number.")
                    return

                if nth_last <= 0:
                    print("❌ Message index must be greater than 0.")
                    return

                group = selected_groups[grp_idx]

                try:
                    offset = nth_last - 1

                    messages = await client.get_messages(
                        group,
                        limit=1,
                        offset_id=0,
                        add_offset=offset
                    )

                    if not messages:
                        print("❌ That message does not exist (index too large).")
                        return

                    message = messages[0]

                    me = await client.get_me()
                    my_id = me.id
                    my_name = (me.first_name or "").lower()
                    my_last_name = (me.last_name or "").lower()
                    my_username = (me.username or "").lower()

                    print("\n📝 Message details:")
                    await _print_single_message(group, message, 60, my_id, my_name, my_last_name, my_username)

                    if message.is_reply:
                        try:
                            replied = await message.get_reply_message()
                            if replied:
                                print("📝 Replied-to message:")
                                await _print_single_message(group, replied, 60, my_id, my_name, my_last_name, my_username)
                        except Exception:
                            pass

                    if message.reactions and message.reactions.recent_reactions:
                        print("📝 Reaction Details:")
                        for reaction in message.reactions.recent_reactions:
                            try:
                                user = await client.get_entity(reaction.peer_id)
                                emoji = getattr(reaction.reaction, 'emoticon', str(reaction.reaction))
                                timestamp = reaction.date.astimezone().strftime("%Y-%m-%d %H:%M:%S")
                                print(f"• {user.first_name} reacted with {emoji} at {timestamp}")
                            except Exception:
                                pass

                    if message.sender_id == my_id:
                        if message.date < datetime.datetime.now(datetime.timezone.utc) - datetime.timedelta(days=7):
                            print("❌ Message is older than 7 days. Telegram no longer provides this information.")
                            return

                        entity = await client.get_entity(group)

                        if getattr(entity, "username", None):
                            read_state = await client(functions.messages.GetPeerDialogsRequest(
                                peers=[entity]
                            ))
                            dialog = read_state.dialogs[0]
                            if dialog.read_outbox_max_id >= message.id:
                                print("📘 Message has been read.")
                            else:
                                print("📕 Message has NOT been read.")
                        else:
                            readers = await client(functions.messages.GetMessageReadParticipantsRequest(
                                peer=group,
                                msg_id=message.id
                            ))
                            if not readers:
                                print("📕 Message has not been read by anyone.")
                            else:
                                print("📘 Message read by:")
                                for user in readers:
                                    entity = await client.get_entity(user.user_id)
                                    timestamp = datetime.datetime.now().astimezone().strftime("%Y-%m-%d %H:%M:%S")
                                    print(f"  • {entity.first_name} ({entity.id}) at {timestamp}")

                except Exception as e:
                    print(f"❌ Failed to retrieve details: {e}")

                return

            if command.strip() == "<show>":
                print("Current active groups (use these as group labels):")
                if not selected_groups:
                    print("(No selected groups)")
                for i, g in enumerate(selected_groups):
                    name = getattr(g, 'title', None) or getattr(g, 'name', None) or str(g)
                    print(f"{i+1}. {name}")
                return


            def format_status(stat):
                if not stat:
                    return "Unknown"
                if isinstance(stat, types.UserStatusOnline):
                    return "Online"
                if isinstance(stat, types.UserStatusOffline):
                    was = getattr(stat, 'was_online', None)
                    if was:
                        local = was.astimezone()
                        return "Offline (Last Online: " + local.strftime("%d/%m/%y, %H:%M:%S") + ")"
                    return "Offline"
                if isinstance(stat, types.UserStatusRecently):
                    return "Recently"
                if isinstance(stat, types.UserStatusLastWeek):
                    return "Last Week"
                if isinstance(stat, types.UserStatusLastMonth):
                    return "Last Month"
                return str(stat)

            online_match = re.match(r"<online(\d+)>", command)
            if online_match:
                import unicodedata
                import string
                
                grp_idx = int(online_match.group(1)) - 1
                if 0 <= grp_idx < len(selected_groups):
                    entity = selected_groups[grp_idx]
                    try:
                        admin_res = await client(GetParticipantsRequest(
                            channel=entity,
                            filter=ChannelParticipantsAdmins(),
                            offset=0,
                            limit=200,
                            hash=0
                        ))
                        admins = admin_res.users or []
                        if not admins:
                            print(f"ℹ️ No admins found in {entity.title}")
                            return
                        
                        def clean_name(name):
                            """Remove non-English characters (foreign/emojis) from names"""
                            if not name:
                                return "(No name)"
                            cleaned = ''.join(
                                c for c in name 
                                if ord(c) < 128 or c in ' -'
                            ).strip()
                            if not cleaned:
                                cleaned = "(No name)"
                            if len(cleaned) > 23:
                                cleaned = cleaned[:20] + "..."
                            return cleaned
                        
                        show_members = True
                        all_participants = None
                        try:
                            all_participants = await client.get_participants(entity, limit=5000)
                            member_count = len(all_participants) if all_participants else 0
                            if member_count > 20:
                                show_members = False
                        except Exception:
                            pass
                        
                        # fetch regular members (if group has ≤20 members, to avoid overflowing the terminal)
                        members = []
                        if show_members:
                            try:
                                all_users = await client.get_participants(entity, limit=200)
                                admin_ids = {u.id for u in admins}
                                members = [u for u in all_users if u.id not in admin_ids]
                            except Exception:
                                members = []

                        def prepare_list(user_list):
                            now_ts = datetime.datetime.now(datetime.timezone.utc).timestamp()
                            entries = []
                            for u in user_list:
                                stat = u.status
                                is_recent = isinstance(stat, types.UserStatusRecently)
                                if isinstance(stat, types.UserStatusOnline):
                                    last_ts = now_ts
                                elif isinstance(stat, types.UserStatusOffline):
                                    was = getattr(stat, 'was_online', None)
                                    last_ts = was.timestamp() if was else 0
                                else:
                                    last_ts = 0
                                entries.append((is_recent, last_ts, u))
                            entries.sort(key=lambda x: (0 if x[0] else 1, -x[1]))
                            return [e[2] for e in entries]

                        sorted_admins = prepare_list(admins)
                        sorted_members = prepare_list(members) if show_members else []

                        if not show_members:
                            print(f"📋 Admins in group '{entity.title}' (>20 members - admins only):\n")
                        else:
                            print(f"📋 Admins in group '{entity.title}':\n")

                        rows = []

                        for user in sorted_admins:
                            full_name = f"{user.first_name or ''} {user.last_name or ''}".strip()
                            full_name = clean_name(full_name)
                            username = f"@{user.username}" if user.username else "(No username)"
                            admin_title = "Admin"
                            for p in admin_res.participants:
                                if p.user_id == user.id and getattr(p, 'rank', None):
                                    admin_title = p.rank
                                    break
                            status_str = format_status(user.status)
                            rows.append((full_name, username, admin_title, status_str))

                        if sorted_members and show_members:
                            for user in sorted_members:
                                full_name = f"{user.first_name or ''} {user.last_name or ''}".strip()
                                full_name = clean_name(full_name)
                                username = f"@{user.username}" if user.username else "(No username)"
                                status_str = format_status(user.status)
                                rows.append((full_name, username, "Member", status_str))

                        name_width = max((len(r[0]) for r in rows), default=20)
                        name_width = min(max(name_width, 20), 23)
                        username_width = max((len(r[1]) for r in rows), default=12)
                        admin_width = max((len(r[2]) for r in rows), default=6)

                        printed_admins = False
                        for user in sorted_admins:
                            full_name = clean_name(f"{user.first_name or ''} {user.last_name or ''}".strip())
                            username = f"@{user.username}" if user.username else "(No username)"
                            admin_title = "Admin"
                            for p in admin_res.participants:
                                if p.user_id == user.id and getattr(p, 'rank', None):
                                    admin_title = p.rank
                                    break
                            status_str = format_status(user.status)
                            print(f"👤 {full_name:<{name_width}} | {username:<{username_width}} | {admin_title:<{admin_width}} | {status_str}")
                            printed_admins = True

                        if sorted_members and show_members:
                            if printed_admins:
                                print("\n📋 Members:")
                            for user in sorted_members:
                                full_name = clean_name(f"{user.first_name or ''} {user.last_name or ''}".strip())
                                username = f"@{user.username}" if user.username else "(No username)"
                                status_str = format_status(user.status)
                                print(f"👤 {full_name:<{name_width}} | {username:<{username_width}} | {'Member':<{admin_width}} | {status_str}")

                    except Exception as e:
                        print(f"❌ Failed to fetch admins: {e}")
                else:
                    print("❗ Invalid group number. Please try a different number.")
                return

            if command.strip() == "<clear>" or command.strip() == "c":
                dialogs = await client.get_dialogs()
                dialog_by_id = {d.id: d for d in dialogs}
                ack_tasks = []
                reports = []
                for group in selected_groups:
                    dialog = dialog_by_id.get(group.id)
                    if not dialog:
                        continue
                    unread = getattr(dialog, 'unread_count', 0) or 0
                    if unread <= 0:
                        continue
                    top_msg = getattr(dialog, 'top_message', None)
                    if not top_msg:
                        latest = await client.get_messages(group, limit=1)
                        if latest:
                            top_msg = latest[0].id
                    if not top_msg:
                        continue
                    reports.append((group.id, group.name, unread))
                    ack_tasks.append(client.send_read_acknowledge(
                        group,
                        max_id=top_msg,
                        clear_mentions=False
                    ))
                if ack_tasks:
                    await asyncio.gather(*ack_tasks, return_exceptions=True)
                if reports:
                    for gid, name, cnt in reports:
                        label = next((i + 1 for i, g in enumerate(selected_groups) if getattr(g, 'id', None) == gid), None)
                        label_suffix = f" [{label}]" if label is not None else ""
                        print(f"🧹Cleared {cnt} messages in {name}{label_suffix}")
                else:
                    print("ℹ️  No unread messages found.")
                return

            if command.strip() == "<switch>":
                selected_ids = await select_groups(client, config)
                dialogs = await client.get_dialogs()
                selected_groups.clear()
                for d in dialogs:
                    if d.id in selected_ids:
                        selected_groups.append(d)
                print(f"✅ Selected groups updated. Now monitoring {len(selected_groups)} group(s).")
                return

            reply_match = re.match(r"<reply(\d*)>(.+)", command)
            if reply_match:
                group_num_str = reply_match.group(1)
                msg_text = reply_match.group(2).strip()


                async def _reply_to_message(reply_text, search_text=None, target_group_num=None):
                    nonlocal msg_text
                    reply_text = reply_text.replace('\\n', '\n')

                    if target_group_num is not None:
                        search_groups = [selected_groups[target_group_num - 1]] if 0 < target_group_num <= len(selected_groups) else selected_groups
                    else:
                        search_groups = selected_groups
                    
                    if search_text:
                        recent_msgs = await get_last_message(search_groups, count=1000)
                        target = None
                        search_text_lower = search_text.lower()
                        for grp, m in recent_msgs:
                            if search_text_lower in (m.message or "").lower():
                                target = (grp, m)
                                break
                        if not target:
                            print(f"⚠️ No messages found containing '{search_text}'")
                            return
                    else:
                        recent_msgs = await get_last_message(search_groups, count=1)
                        if not recent_msgs:
                            print("⚠️ Not enough messages to reply to")
                            return
                        target = recent_msgs[0]
                    
                    me = await client.get_me()
                    my_id = me.id
                    my_name = (me.first_name or "").lower()
                    my_last_name = (me.last_name or "").lower()
                    my_username = (me.username or "").lower()
                    
                    target_group, target_msg = target
                    if search_text:
                        await _print_single_message(target_group, target_msg, 60, my_id, my_name, my_last_name, my_username)
                    
                    if reply_text.startswith('x !'):
                        sent_msg = await client.send_message(
                            target_msg.chat_id,
                            reply_text[1:],
                            reply_to=target_msg.id
                        )
                        await asyncio.sleep(2)
                        await client.delete_messages(target_msg.chat_id, sent_msg.id)
                        print("✅ Replied and auto-deleted")
                    else:
                        await client.send_message(
                            target_msg.chat_id,
                            reply_text,
                            reply_to=target_msg.id
                        )
                        print("✅ Replied")

                if msg_text == "<paste>":
                    try:
                        saved = await client.get_entity("me")
                        history = await client.get_messages(saved, limit=1)
                        if not history:
                            print("❌ No message in Saved Messages.")
                            return
                        saved_msg = history[0]
                        if saved_msg.media:
                            target_group_num = int(group_num_str) if group_num_str else None
                            search_groups = [selected_groups[target_group_num - 1]] if target_group_num and 0 < target_group_num <= len(selected_groups) else selected_groups
                            recent_msgs = await get_last_message(search_groups, count=1)
                            if not recent_msgs:
                                print("⚠️ Not enough messages to reply to")
                                return
                            target_group, target_msg = recent_msgs[0]
                            await client.send_file(
                                target_msg.chat_id,
                                saved_msg.media,
                                caption=saved_msg.text or "",
                                reply_to=target_msg.id,
                                link_preview=False
                            )
                        else:
                            await _reply_to_message(saved_msg.text or "", target_group_num=int(group_num_str) if group_num_str else None)
                        print("✅ Replied with saved message")
                    except Exception as e:
                        print(f"❌ Failed to reply: {e}")
                    return

                if msg_text.startswith("?"):
                    content_match = re.match(r"\?(.*?)\?(.*)", msg_text)
                    if not content_match:
                        print("⚠️ Invalid format. Use: <reply>?search?reply or <replyG>?search?reply")
                        return
                    search_content = content_match.group(1).strip()
                    reply_text = content_match.group(2).strip()
                    if not search_content:
                        print("⚠️ Search content cannot be empty")
                        return
                    if not reply_text:
                        print("⚠️ Reply text cannot be empty")
                        return

                    paste_media = None
                    paste_caption = None
                    if reply_text == "<paste>":
                        try:
                            saved = await client.get_entity("me")
                            history = await client.get_messages(saved, limit=1)
                            if not history:
                                print("❌ No message in Saved Messages.")
                                return
                            saved_msg = history[0]
                            if saved_msg.media:
                                paste_media = saved_msg.media
                                paste_caption = saved_msg.text or ""
                                reply_text = None
                            else:
                                reply_text = saved_msg.text or ""
                        except Exception as e:
                            print(f"❌ Failed to get saved message: {e}")
                            return

                    target_group_num = int(group_num_str) if group_num_str else None
                    if target_group_num and 0 < target_group_num <= len(selected_groups):
                        search_groups = [selected_groups[target_group_num - 1]]
                    else:
                        search_groups = selected_groups

                    recent_msgs = await get_last_message(search_groups, count=1000)

                    target = None
                    search_content_lower = search_content.lower()
                    for grp, m in recent_msgs:
                        if search_content_lower in (m.message or "").lower():
                            target = (grp, m)
                            break

                    if not target:
                        print(f"⚠️ No messages found containing '{search_content}'")
                        return

                    me = await client.get_me()
                    my_id = me.id
                    my_name = (me.first_name or "").lower()
                    my_last_name = (me.last_name or "").lower()
                    my_username = (me.username or "").lower()

                    while True:
                        target_group, target_msg = target
                        await _print_single_message(target_group, target_msg, 60, my_id, my_name, my_last_name, my_username)
                        choice = input("Reply to this message? (y/n/c): ").strip().lower()
                        if choice == 'y':
                            if paste_media is not None:
                                await client.send_file(
                                    target_msg.chat_id,
                                    paste_media,
                                    caption=paste_caption,
                                    reply_to=target_msg.id,
                                    link_preview=False
                                )
                                print("✅ Replied with saved message")
                            else:
                                reply_text = reply_text.replace('\\n', '\n')
                                if reply_text.startswith('x !'):
                                    sent_msg = await client.send_message(
                                        target_msg.chat_id,
                                        reply_text[1:],
                                        reply_to=target_msg.id
                                    )
                                    await asyncio.sleep(2)
                                    await client.delete_messages(target_msg.chat_id, sent_msg.id)
                                    print("✅ Replied and auto-deleted")
                                else:
                                    await client.send_message(
                                        target_msg.chat_id,
                                        reply_text,
                                        reply_to=target_msg.id
                                    )
                                    print("✅ Replied")
                            return
                        elif choice == 'n':
                            target = None
                            for grp, m in recent_msgs:
                                if m != target_msg and search_content_lower in (m.message or "").lower():
                                    target = (grp, m)
                                    break
                            if not target:
                                print("No more messages found")
                                return
                        elif choice == 'c':
                            print("Cancelled")
                            return
                        else:
                            print("Please answer y/n/c")
                    return

                group_num = int(group_num_str) if group_num_str else None
                if group_num and 0 < group_num <= len(selected_groups):
                    search_groups = [selected_groups[group_num - 1]]
                else:
                    search_groups = selected_groups
                
                recent_msgs = await get_last_message(search_groups, count=1)
                if not recent_msgs:
                    print("⚠️ Not enough messages to reply to")
                    return
                target_group, target_msg = recent_msgs[0]
                
                msg_text = msg_text.replace('\\n', '\n')
                if msg_text.startswith('x !'):
                    sent_msg = await client.send_message(
                        target_msg.chat_id,
                        msg_text[1:],
                        reply_to=target_msg.id
                    )
                    await asyncio.sleep(2)
                    await client.delete_messages(target_msg.chat_id, sent_msg.id)
                    print("✅ Replied and auto-deleted")
                else:
                    await client.send_message(
                        target_msg.chat_id,
                        msg_text,
                        reply_to=target_msg.id
                    )
                    print("✅ Replied")
                return

            match = re.match(r"~(\d*)$", command.strip())
            if match:
                num_str = match.group(1)
                index = int(num_str) - 1 if num_str else 0
                if index < 0:
                    print("⚠️ Invalid message index")
                    return
                recent_msgs = await get_last_message(selected_groups, count=index + 1)
                if not recent_msgs or len(recent_msgs) <= index:
                    print("⚠️ Not enough messages to reply to")
                    return
                target_group, target_msg = recent_msgs[index]
                
                me = await client.get_me()
                my_id = me.id
                my_name = (me.first_name or "").lower()
                my_last_name = (me.last_name or "").lower()
                my_username = (me.username or "").lower()
                
                print("\n📋 Message to be reported:")
                await _print_single_message(target_group, target_msg, 60, my_id, my_name, my_last_name, my_username)
                
                while True:
                    confirmation = input("Confirm report? (y/n): ").strip().lower()
                    if confirmation == 'y':
                        last_sent_message = await client.send_message(
                            target_msg.chat_id,
                            "@report",
                            reply_to=target_msg.id
                        )
                        print(f"✅ Replied with @report to global message #{index + 1} from {target_group.name}.")
                        break
                    elif confirmation == 'n':
                        print("❌ Report cancelled.")
                        break
                    else:
                        print("Please answer y or n.")
                return

            match = re.match(r"<react(\d*)>(.*)$", command.strip(), re.IGNORECASE)
            if match:
                # emoji aliases
                EMOJI_MAP = {
                    "": "👍",
                    "good": "👍",
                    "down": "👎",
                    "heart": "❤️",
                    "ok": "👌",
                    "fire": "🔥",
                    "xd": "🤣",
                    "see": "👀",
                    "eye": "👀",
                    "grin": "😁",
                    "cele": "🎉",
                    "hundred": "💯",
                    "cooltext": "🆒",
                    "cool": "😎",
                    "pen": "✍",
                    "clap": "👏",
                    "sad": "😢",
                    "whale": "🐳",
                    "moon": "🌚",
                    "ghost": "👻",
                    "pill": "💊",
                    "light": "⚡",
                    "lightning": "⚡",
                    "salute": "\U0001FAE1"
                }
                num_str = match.group(1)
                emoji_text = match.group(2).strip().lower()
                index = int(num_str) - 1 if num_str else 0
                if index < 0:
                    print("⚠️ Invalid message index")
                    return
                content_search_match = re.match(r"\?(.+?)\?(.*)", emoji_text)
                if content_search_match:
                    content_in_message = content_search_match.group(1).strip()
                    emoji_key = content_search_match.group(2).strip().lower()
                    emoji = EMOJI_MAP.get(emoji_key, EMOJI_MAP[""])
                    recent_msgs = await get_last_message(selected_groups, count=1000)
                    me = await client.get_me()
                    my_id = me.id
                    my_name = (me.first_name or "").lower()
                    my_last_name = (me.last_name or "").lower()
                    my_username = (me.username or "").lower()
                    for grp, msg in recent_msgs:
                        if content_in_message in (msg.message or ""):
                            await _print_single_message(grp, msg, 60, my_id, my_name, my_last_name, my_username)
                            answer = input("React to this message? (y/n/c): ").strip().lower()
                            if answer == "c":
                                print("🔹 Search cancelled.")
                                return
                            if answer == "n":
                                continue
                            if answer == "y":
                                try:
                                    await client(
                                        SendReactionRequest(
                                            peer=msg.chat_id,
                                            msg_id=msg.id,
                                            reaction=[ReactionEmoji(emoticon=emoji)]
                                        )
                                    )
                                    print(f"✅ Reacted {emoji} to selected message.")
                                except Exception as e:
                                    print(f"⚠️ Failed to react: {e}")
                                break
                    else:
                        print("⚠️ No message found containing that content.")
                    return

                emoji = EMOJI_MAP.get(emoji_text, EMOJI_MAP[""])
                recent_msgs = await get_last_message(selected_groups, count=index + 1)
                if not recent_msgs or len(recent_msgs) <= index:
                    print("⚠️ Not enough messages to react to")
                    return
                target_group, target_msg = recent_msgs[index]
                try:
                    await client(
                        SendReactionRequest(
                            peer=target_msg.chat_id,
                            msg_id=target_msg.id,
                            reaction=[ReactionEmoji(emoticon=emoji)]
                        )
                    )
                    print(f"✅ Reacted {emoji} to global message #{index + 1} from {target_group.name}.")
                except Exception as e:
                    print(f"⚠️ Failed to react: {e}")
                return

            paste_match = re.match(r"<paste(\d+)>", command.strip())
            if paste_match:
                grp_idx = int(paste_match.group(1)) - 1
                if 0 <= grp_idx < len(selected_groups):
                    try:
                        saved = await client.get_entity("me")
                        history = await client.get_messages(saved, limit=1)
                        if not history:
                            print("❌ No message in Saved Messages.")
                            return
                        msg = history[0]
                        msg_id = msg.id
                        target = selected_groups[grp_idx]
                        if msg.media:
                            await client.send_file(
                                target,
                                msg.media,
                                caption=msg.text or "",
                                link_preview=False
                            )

                        else:
                            await client.send_message(
                                target,
                                msg.text or "",
                                link_preview=False
                            )
                        print(f"✅ Sent message to {target.name}")
                        
                        await asyncio.sleep(0.5)
                        await client.delete_messages(saved, msg_id)
                        print(f"✅ Auto-deleted message from Saved Messages")
                    except Exception as e:
                        print(f"❌ Failed to send: {e}")
                else:
                    print("❌ Invalid group number.")
                return

            if command.startswith("<edit"):
                header_match = re.match(r"<edit(\d*)", command)
                if not header_match:
                    print("⚠️ Invalid edit command")
                    return

                index = 0
                if header_match.group(1):
                    index = max(int(header_match.group(1)) - 1, 0)

                keyword_match = re.search(r"\?(.*?)\?", command)
                keywords = []
                if keyword_match:
                    keywords = keyword_match.group(1).lower().split()

                try:
                    new_text = command.split(">", 1)[1].strip()
                    new_text = new_text.replace('\\n', '\n')
                except IndexError:
                    print("⚠️ No edit content provided")
                    return
                if not new_text:
                    print("⚠️ Edit content is empty")
                    return

                SEARCH_LIMIT = max(1000, (index + 1) * 5)
                recent_msgs = await get_last_message(
                    selected_groups,
                    count=SEARCH_LIMIT
                )
                if not recent_msgs:
                    print("⚠️ No messages found")
                    return

                matches = []
                for group, msg in recent_msgs:

                    if not msg.out:
                        continue

                    if keywords:
                        text = (msg.message or "").lower()
                        if not all(word in text for word in keywords):
                            continue
                    matches.append((group, msg))
                if len(matches) <= index:
                    print("⚠️ Not enough matching messages")
                    return
                target_group, target_msg = matches[index]

                try:
                    await client.edit_message(
                        target_group.id,
                        target_msg.id,
                        new_text
                    )
                    print(
                        f"✏️ Edited message #{index+1}"
                        + (f" matching {keywords}" if keywords else "")
                    )
                    if new_text.startswith('x !'):
                        await asyncio.sleep(2)
                        await client.delete_messages(target_group.id, target_msg.id)
                        print("✅ Edited message auto-deleted")
                except Exception as e:
                    print(f"⚠️ Failed to edit message: {e}")
                return


            extract_match = re.match(r"<extract(\d+)>\s*(\d+)", command.strip())
            if extract_match:
                grp_idx = int(extract_match.group(1)) - 1
                nth_last = int(extract_match.group(2))
                if not (0 <= grp_idx < len(selected_groups)):
                    print("❌ Invalid group number.")
                    return
                if nth_last <= 0:
                    print("❌ Message index must be greater than 0.")
                    return
                group = selected_groups[grp_idx]
                saved = await client.get_entity("me")
                try:

                    offset = nth_last - 1
                    messages = await client.get_messages(
                        group,
                        limit=1,
                        offset_id=0,
                        add_offset=offset
                    )
                    if not messages:
                        print("❌ That message does not exist (index too large).")
                        return
                    message = messages[0]
                    await client.forward_messages(
                        entity=saved,
                        messages=message,
                        from_peer=group
                    )
                    print(
                        f"✅ Extracted the {nth_last}th last message from {group.name} to Saved Messages."
                    )
                except Exception as e:
                    print(f"❌ Extraction failed: {e}")
                return
            

            play_match = re.match(r"<play(\d+)>\s*(\d+)", command.strip())
            if play_match:
                grp_idx = int(play_match.group(1)) - 1
                nth_last = int(play_match.group(2))
                if not (0 <= grp_idx < len(selected_groups)):
                    print("❌ Invalid group number.")
                    return
                if nth_last <= 0:
                    print("❌ Message index must be greater than 0.")
                    return
                group = selected_groups[grp_idx]
                try:

                    offset = nth_last - 1
                    messages = await client.get_messages(
                        group,
                        limit=1,
                        offset_id=0,
                        add_offset=offset
                    )
                    if not messages:
                        print("❌ That message does not exist (index too large).")
                        return
                    msg = messages[0]

                    is_audio = False
                    if msg.audio:
                        is_audio = True
                    elif msg.document:
                        mime = getattr(msg.document, "mime_type", "")
                        if mime and mime.startswith("audio"):
                            is_audio = True
                    if not is_audio:
                        print("❌ The selected message is not a song/audio file.")
                        return
                    print("🎵 Downloading audio...")

                    file_path = await msg.download_media()
                    if not file_path:
                        print("❌ Failed to download the audio file.")
                        return
                    print(f"▶️ Now playing: {file_path}")

                    try:
                        import sounddevice as sd
                        import soundfile as sf

                        data, samplerate = sf.read(file_path)

                        sd.play(data, samplerate)
                        sd.wait()
                    except Exception as e:
                        print(f"❌ Could not play audio: {e}")
                except Exception as e:
                    print(f"❌ Play handler failed: {e}")
                return

            if command.startswith("<delete"):
                index = 0
                num_match = re.match(r"<delete(\d+)>", command)
                if num_match:
                    index = int(num_match.group(1)) - 1
                    if index < 0:
                        index = 0
                keyword_match = re.search(r"\?(.*?)\?", command)
                keywords = []
                if keyword_match:
                    keywords = keyword_match.group(1).lower().split()
                SEARCH_LIMIT = max(50, (index + 1) * 5)
                recent_msgs = await get_last_message(
                    selected_groups,
                    count=SEARCH_LIMIT
                )
                if not recent_msgs:
                    print("⚠️ No messages found")
                    return

                matches = []
                for group, msg in recent_msgs:

                    if not msg.out:
                        continue

                    if keywords:
                        text = (msg.message or "").lower()
                        if not all(word in text for word in keywords):
                            continue
                    matches.append((group, msg))
                if len(matches) <= index:
                    print("⚠️ Not enough matching messages")
                    return
                target_group, target_msg = matches[index]
                try:
                    await client.delete_messages(
                        target_group.id,
                        target_msg.id
                    )
                    print(
                        f"✅ Deleted message #{index+1}"
                        + (f" matching {keywords}" if keywords else "")
                    )
                except Exception as e:
                    print(f"⚠️ Failed to delete: {e}")
                return


            match = re.match(r"<unreact(\d+)>", command.strip(), re.IGNORECASE)
            if match:
                group_label = match.group(1)
                group_index = int(group_label) - 1
                try:
                    group = selected_groups[group_index]
                except IndexError:
                    print(f"⚠️ No group found with label {group_label}")
                    return
                if not group:
                    print(f"⚠️ No group found with label {group_label}")
                    return

                me = await client.get_me()
                my_id = me.id

                offset_id = 0
                found_message = False

                while True:
                    history = await client(GetHistoryRequest(
                        peer=group,
                        offset_id=0,
                        offset_date=None,
                        add_offset=0,
                        limit=50,
                        max_id=offset_id,
                        min_id=0,
                        hash=0
                    ))

                    if not history.messages:
                        break

                    for msg in history.messages:
                        reactions_obj = getattr(msg, "reactions", None)
                        if reactions_obj and getattr(reactions_obj, "recent_reactions", None):
                            reacted_by_me = None
                            for rr in reactions_obj.recent_reactions:
                                if getattr(rr, "my", False) or getattr(rr, "peer_id", None) == my_id or getattr(getattr(rr, "peer_id", None), "user_id", None) == my_id:
                                    reacted_by_me = getattr(rr, "reaction", None)
                                    break

                            if reacted_by_me:
                                found_message = True
                                local_ts = msg.date.astimezone()
                                message_text = getattr(msg, 'message', '') or '*non-text*'
                                reaction_text = getattr(reacted_by_me, 'emoticon', str(reacted_by_me))
                                print(f"\n[{local_ts.strftime('%Y-%m-%d %H:%M:%S')}]")
                                if getattr(msg, "sender_id", None) == my_id:
                                    sender = "You"
                                else:
                                    sender = f"User {msg.sender_id}"
                                print(f"From: {sender}")
                                print(f"Content: {message_text}")
                                print(f"Your reaction: {reaction_text}")

                                answer = input("Unreact this message? (y/n/c): ").strip().lower()
                                if answer == "c":
                                    print("🔹 Unreact cancelled.")
                                    return
                                elif answer == "n":
                                    continue
                                elif answer == "y":
                                    try:
                                        await client(SendReactionRequest(
                                            peer=group,
                                            msg_id=msg.id,
                                            reaction=[]
                                        ))
                                        print(f"✅ Removed your reaction from message ID {msg.id}.")
                                    except Exception as e:
                                        print(f"⚠️ Failed to unreact: {e}")
                                    return

                    offset_id = history.messages[-1].id - 1
                    if offset_id <= 0:
                        break

                if not found_message:
                    print("⚠️ No message found with your reaction in this group")
                return

            print("❌ Unknown command")

        while True:
            cmd = input("\nEnter command: ")
            await execute_command(cmd)


if __name__ == "__main__":
    try:
        asyncio.run(main())
    except KeyboardInterrupt:
        print("\n\nExiting safely; see you soon.")
        program_end()
    except Exception:
        print("\n🚨🚨 A fatal error has occurred. 🚨🚨\n")
        tb = traceback.format_exc()
        tb = tb.replace(str(BASE_DIR), "<PROJECT_DIR>")
        tb = re.sub(r"[A-Z]:\\[^:\n]*", "<ABS_PATH>", tb)
        tb = re.sub(r"/[^:\n]*", "<ABS_PATH>", tb)
        print(tb)  # sanitised traceback
        unexpected_error()

# ========== END OF CODE ==========
