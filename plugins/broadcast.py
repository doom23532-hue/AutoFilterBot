from telegram.ext import CommandHandler
from telegram.error import Forbidden, RetryAfter
from database import users_col
import asyncio

ADMIN_ID = 1864719844


# =========================
# BROADCAST
# =========================
async def broadcast(update, context):

    user_id = update.effective_user.id

    # =========================
    # ADMIN CHECK
    # =========================
    if user_id != ADMIN_ID:
        return

    message = update.message

    # =========================
    # REPLY CHECK
    # =========================
    if not message.reply_to_message:

        await message.reply_text(
            "❌ Reply to any message/photo/video/document\n\n"
            "Then use:\n"
            "/broadcast"
        )

        return

    broadcast_message = message.reply_to_message

    users = users_col.find()

    success = 0
    failed = 0
    blocked = 0

    # =========================
    # STATUS
    # =========================
    status = await message.reply_text("📢 Broadcast Started...\n\n" "⏳ Please wait...")

    # =========================
    # SEND TO ALL USERS
    # =========================
    async for user in users:

        target_id = user.get("user_id")

        if not target_id:
            failed += 1
            continue

        try:

            await context.bot.copy_message(
                chat_id=target_id,
                from_chat_id=message.chat.id,
                message_id=broadcast_message.message_id,
            )

            success += 1

            # Small delay to reduce rate-limit pressure
            await asyncio.sleep(0.05)

        except Forbidden:

            # User blocked the bot / bot can't access user
            blocked += 1

            try:
                await users_col.delete_one({"user_id": target_id})
            except Exception as e:
                print(f"Failed removing blocked user " f"{target_id}: {e}")

        except RetryAfter as e:

            # Telegram FloodWait / RetryAfter
            print(f"FloodWait: waiting {e.retry_after} seconds")

            await asyncio.sleep(e.retry_after)

            try:

                await context.bot.copy_message(
                    chat_id=target_id,
                    from_chat_id=message.chat.id,
                    message_id=broadcast_message.message_id,
                )

                success += 1

            except Forbidden:

                blocked += 1

                try:
                    await users_col.delete_one({"user_id": target_id})
                except:
                    pass

            except Exception as retry_error:

                print(f"Retry failed for {target_id}: " f"{retry_error}")

                failed += 1

        except Exception as e:

            print(f"Broadcast failed for {target_id}: {e}")

            failed += 1

        # =========================
        # UPDATE PROGRESS
        # =========================
        total_done = success + failed + blocked

        if total_done % 100 == 0:

            try:

                await status.edit_text(
                    "📢 Broadcasting...\n\n"
                    f"👥 Processed : {total_done}\n"
                    f"✅ Sent : {success}\n"
                    f"🚫 Blocked : {blocked}\n"
                    f"❌ Failed : {failed}"
                )

            except Exception:
                pass

    # =========================
    # FINAL REPORT
    # =========================
    await status.edit_text(
        "✅ <b>Broadcast Completed</b>\n\n"
        f"📨 Sent : <b>{success}</b>\n"
        f"🚫 Blocked : <b>{blocked}</b>\n"
        f"❌ Failed : <b>{failed}</b>\n\n"
        "🎯 Broadcast finished successfully.",
        parse_mode="HTML",
    )


# =========================
# HANDLER
# =========================
broadcast_handler = CommandHandler("broadcast", broadcast)
