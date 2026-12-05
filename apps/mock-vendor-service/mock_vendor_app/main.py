from ixentia_sdk import create_service_app

from mock_vendor_app.presentation.routes import router

app = create_service_app(service_name="mock-vendor-service", routers=[router])
