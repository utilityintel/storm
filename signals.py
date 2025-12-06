from blinker import Namespace

# A namespace for our application's signals
_signals = Namespace()

# Define the user_logged_in signal
user_logged_in = _signals.signal('user-logged-in')