from secrets import randbelow

COURIER_TRANSITIONS = {
    "assigned": {"accepted"},
    "accepted": {"picked_up"},
    "picked_up": {"out_for_delivery"},
    "out_for_delivery": {"delivered"},
}

def generate_delivery_code() -> str:
    return f"{randbelow(900000) + 100000}"
