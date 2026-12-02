"""Seed the dashboard database with fictional demo data (sample project).

All names, questions, and numbers are invented for the demo — no real
users, clients, or employer data.
"""
import random

from db import DB_PATH, connect, init_db

random.seed(42)

USERS = [
    ("Asha Patel", "asha@example.com"),
    ("Ben Carter", "ben@example.com"),
    ("Cleo Nguyen", "cleo@example.com"),
    ("Dan Okafor", "dan@example.com"),
]

CONVERSATIONS = [
    ("How do I reset my password?", False),
    ("What is the refund policy?", False),
    ("Help me update my email address", False),
    ("Exchange a damaged item", True),
    ("Delivery times for express shipping", False),
    ("Two-factor authentication setup", False),
]

ASSISTANT_REPLIES = [
    "Go to Settings, choose Security, then Reset Password.",
    "Refunds are available within 30 days for unused items.",
    "Go to Settings, choose Profile, then edit the email field.",
    "I could not find a reliable answer, so I escalated this to a human.",
    "Standard delivery takes 3 to 5 business days.",
    "Turn on two-factor authentication in Settings under Security.",
]


def main() -> None:
    init_db(DB_PATH)
    with connect(DB_PATH) as conn:
        conn.execute("DELETE FROM feedback")
        conn.execute("DELETE FROM messages")
        conn.execute("DELETE FROM conversations")
        conn.execute("DELETE FROM users")
        user_ids = []
        for name, email in USERS:
            cur = conn.execute(
                "INSERT INTO users (name, email) VALUES (?, ?)", (name, email))
            user_ids.append(cur.lastrowid)
        for i, (title, escalated) in enumerate(CONVERSATIONS):
            cur = conn.execute(
                "INSERT INTO conversations (user_id, title, escalated) "
                "VALUES (?, ?, ?)",
                (user_ids[i % len(user_ids)], title, 1 if escalated else 0))
            conv_id = cur.lastrowid
            conn.execute(
                "INSERT INTO messages (conversation_id, role, content) "
                "VALUES (?, 'user', ?)", (conv_id, title))
            conn.execute(
                "INSERT INTO messages (conversation_id, role, content, response_ms) "
                "VALUES (?, 'assistant', ?, ?)",
                (conv_id, ASSISTANT_REPLIES[i], random.randint(400, 1800)))
            if not escalated:
                conn.execute(
                    "INSERT INTO feedback (conversation_id, rating) VALUES (?, ?)",
                    (conv_id, random.randint(4, 5)))
    print(f"Seeded {DB_PATH}: {len(USERS)} users, {len(CONVERSATIONS)} conversations")


if __name__ == "__main__":
    main()
