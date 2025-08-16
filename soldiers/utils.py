# soldiers/utils.py

def is_valid_iranian_national_id(input_code: str) -> bool:
    """
    Checks if a given string is a valid Iranian National ID.
    This function is self-contained and has no external dependencies.
    """
    if not isinstance(input_code, str) or not input_code.isdigit():
        return False

    if len(input_code) != 10:
        return False

    check_digit = int(input_code[-1])
    s = sum(int(input_code[i]) * (10 - i) for i in range(9))
    remainder = s % 11

    if remainder < 2:
        return check_digit == remainder
    else:
        return check_digit == 11 - remainder