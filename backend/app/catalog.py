"""The colors and forms a flower can have. Edit names here."""
COLORS = {"red": "قرمز", "pink": "صورتی", "white": "سفید", "yellow": "زرد",
          "blue": "آبی", "purple": "بنفش", "mixed": "ترکیبی"}
SINGLE, BOUQUET = "تک شاخه", "دسته گل"

# Home-page filters and the admin's price buttons come from this list.
# To add a category, add its name here.
FORMS = [BOUQUET, SINGLE]
CARD = "6219-8614-0494-6666 — ملیکا عبیدانی"
SUPPORT = "@AngoloSoka"


def pay_text(order_id):
    return (f"عکس بعدی که در چت ربات می‌فرستید، رسید سفارش #{order_id} خواهد بود.\n"
            f"بعد از تأیید به شما خبر می‌دهم :)\nاگر کمک لازم داشتید: {SUPPORT}")
