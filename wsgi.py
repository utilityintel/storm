import sys
import logging

logging. basicConfig(stream=sys.stderr)

sys.path.insert(0, '/var/www/storm.utilityintel.co.uk/html/')
                     
from run import app as application 