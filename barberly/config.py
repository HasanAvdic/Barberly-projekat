import os
from datetime import time


class Config:
    SECRET_KEY = os.environ.get('SECRET_KEY', 'barberly-dev-key-change-in-prod')
    DATABASE = os.environ.get('DATABASE', 'barberly.db')

    # Radno vrijeme
    WORK_START = time(8, 0)
    WORK_END   = time(16, 0)
    WORK_DAYS  = [0, 1, 2, 3, 4, 5]   # Pon–Sub
    SLOT_STEP  = 15                     # minuta

    DAY_NAMES = ['Pon', 'Uto', 'Sri', 'Čet', 'Pet', 'Sub', 'Ned']

    # Email (SMTP)
    MAIL_SERVER   = os.environ.get('MAIL_SERVER', 'smtp.gmail.com')
    MAIL_PORT     = int(os.environ.get('MAIL_PORT', 587))
    MAIL_USERNAME = os.environ.get('MAIL_USERNAME', '')
    MAIL_PASSWORD = os.environ.get('MAIL_PASSWORD', '')
    MAIL_SENDER   = os.environ.get('MAIL_SENDER', 'noreply@barberly.com')


class TestConfig(Config):
    TESTING = True
    DATABASE = '/tmp/barberly_test.db'
