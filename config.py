# config.py
import os
from dotenv import load_dotenv

# Load environment variables from .env file (for local testing, if you create a .env)
# On IBM Cloud, these will be set in the dashboard instead.
load_dotenv()

# --- Application Config ---
SECRET_KEY = os.getenv('SECRET_KEY', 'a-very-strong-secret-key-for-production')

# --- WatsonX Config ---
# We get these from the environment variables set in the Code Engine dashboard
WATSONX_INTEGRATION_ID = os.getenv('WATSONX_INTEGRATION_ID')
WATSONX_REGION = os.getenv('WATSONX_REGION')
WATSONX_SERVICE_INSTANCE_ID = os.getenv('WATSONX_SERVICE_INSTANCE_ID')

# --- IBM Db2 Database Config ---
# These are also set in the Code Engine environment variables
DB_HOSTNAME = os.getenv('DB_HOSTNAME')
DB_PORT = os.getenv('DB_PORT')
DB_UID = os.getenv('DB_UID') # This is the username
DB_PWD = os.getenv('DB_PWD') # This is the password
DB_NAME = os.getenv('DB_NAME') # This is the database name (e.g., 'bludb')

# Build the connection string for ibm_db
# This will fail if the environment variables are not set
if all([DB_HOSTNAME, DB_PORT, DB_UID, DB_PWD, DB_NAME]):
    DB_CONN_STRING = (
        f"DATABASE={DB_NAME};"
        f"HOSTNAME={DB_HOSTNAME};"
        f"PORT={DB_PORT};"
        f"PROTOCOL=TCPIP;"
        f"UID={DB_UID};"
        f"PWD={DB_PWD};"
        f"SECURITY=SSL;"  # Db2 Warehouse often requires SSL
    )
else:
    print("WARNING: Database credentials are not fully set in the environment.")
    DB_CONN_STRING = None

# --- WatsonX Widget ---
# We build the widget HTML string here, once.
if WATSONX_INTEGRATION_ID:
    WATSONX_CHAT_WIDGET = f'''
<script>
window.watsonAssistantChatOptions = {{
  integrationID: "{WATSONX_INTEGRATION_ID}",
  region: "{WATSONX_REGION}",
  serviceInstanceID: "{WATSONX_SERVICE_INSTANCE_ID}",
  onLoad: function(instance) {{ instance.render(); }}
}};
setTimeout(function(){{
  const t=document.createElement('script');
  t.src="https://web-chat.global.assistant.watson.appdomain.cloud/versions/" + (window.watsonAssistantChatOptions.clientVersion || 'latest') + "/WatsonAssistantChatEntry.js";
  document.head.appendChild(t);
}});
</script>
'''
else:
    WATSONX_CHAT_WIDGET = ''