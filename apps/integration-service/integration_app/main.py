from ixentia_sdk import create_service_app

from integration_app.presentation.routes import router

app = create_service_app(service_name="integration-service", routers=[router])
