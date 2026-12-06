"""Validate onboarding data shared by browser API and Streamlit.

This module validates profile fields; browser persistence is handled separately.
"""
import unicodedata


class ProfileError(ValueError):
    pass


def validate_profile(value):
    if not isinstance(value, dict):
        raise ProfileError('Enter your name and age before starting a chat.')
    raw = value.get('name')
    if not isinstance(raw, str):
        raise ProfileError('Enter your name (1–40 characters).')
    name = raw.strip()
    if (not 1 <= len(name) <= 40 or not any(c.isalpha() for c in name)
            or any(not (unicodedata.category(c)[0] in 'LM' or c in " -.'’") for c in name)):
        raise ProfileError('Enter a name of 1–40 characters using letters, spaces, apostrophes, periods or hyphens.')
    raw_age = value.get('age')
    if type(raw_age) not in (str, int):
        raise ProfileError('Enter a whole-number age from 13 to 99.')
    age = str(raw_age).strip()
    if not age.isascii() or not age.isdigit() or not 13 <= int(age) <= 99:
        raise ProfileError('Enter a whole-number age from 13 to 99.')
    return {'name': name, 'age': str(int(age))}
