# Custom display formats: dd-mm-yyyy dates and 12-hour times
DATE_FORMAT = 'd-m-Y'
TIME_FORMAT = 'h:i A'
DATETIME_FORMAT = 'd-m-Y h:i A'
SHORT_DATE_FORMAT = 'd-m-Y'
SHORT_DATETIME_FORMAT = 'd-m-Y h:i A'

# Formats accepted when typing (the first one is what forms show)
DATE_INPUT_FORMATS = ['%d-%m-%Y', '%d/%m/%Y', '%Y-%m-%d']
TIME_INPUT_FORMATS = ['%I:%M %p', '%I:%M:%S %p', '%H:%M:%S', '%H:%M']
DATETIME_INPUT_FORMATS = [
    '%d-%m-%Y %I:%M %p',
    '%d-%m-%Y %H:%M:%S',
    '%d-%m-%Y %H:%M',
    '%Y-%m-%d %H:%M:%S',
]