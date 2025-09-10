# frontend/api/client.py
import httpx
import asyncio
from typing import Dict, Any, Optional
from utils.env import get_api_base_url
import logging

logger = logging.getLogger(__name__)

class APIClient:
    """Simple HTTP client for FastAPI backend communication"""
    
    def __init__(self):
        self.base_url = get_api_base_url()
        self.timeout = 30.0
        
    async def get(self, path: str, params: Optional[Dict] = None) -> Optional[Dict[str, Any]]:
        """Make GET request to API"""
        try:
            async with httpx.AsyncClient(timeout=self.timeout) as client:
                url = f"{self.base_url}{path}"
                response = await client.get(url, params=params or {})
                response.raise_for_status()
                return response.json()
        except httpx.HTTPError as e:
            logger.error(f"HTTP error for GET {path}: {e}")
            raise Exception(f"API request failed: {str(e)}")
        except Exception as e:
            logger.error(f"Unexpected error for GET {path}: {e}")
            raise Exception(f"Request failed: {str(e)}")
    
    async def post(self, path: str, data: Dict[str, Any]) -> Optional[Dict[str, Any]]:
        """Make POST request to API"""
        try:
            async with httpx.AsyncClient(timeout=60.0) as client:  # Longer timeout for strategy building
                url = f"{self.base_url}{path}"
                response = await client.post(url, json=data)
                response.raise_for_status()
                return response.json()
        except httpx.HTTPError as e:
            logger.error(f"HTTP error for POST {path}: {e}")
            if hasattr(e, 'response') and e.response:
                try:
                    error_detail = e.response.json().get('detail', str(e))
                    raise Exception(f"API error: {error_detail}")
                except:
                    raise Exception(f"API request failed: {str(e)}")
            raise Exception(f"API request failed: {str(e)}")
        except Exception as e:
            logger.error(f"Unexpected error for POST {path}: {e}")
            raise Exception(f"Request failed: {str(e)}")
    
    async def load_openapi(self) -> Dict[str, Any]:
        """Load OpenAPI specification from backend"""
        try:
            async with httpx.AsyncClient(timeout=self.timeout) as client:
                url = f"{self.base_url}/openapi.json"
                response = await client.get(url)
                response.raise_for_status()
                return response.json()
        except httpx.HTTPError as e:
            logger.error(f"Failed to load OpenAPI spec: {e}")
            raise Exception(f"Could not connect to backend at {self.base_url}")
        except Exception as e:
            logger.error(f"Unexpected error loading OpenAPI: {e}")
            raise Exception(f"Backend connection failed: {str(e)}")
    
    async def health_check(self) -> bool:
        """Check if backend is healthy"""
        try:
            async with httpx.AsyncClient(timeout=5.0) as client:
                response = await client.get(f"{self.base_url}/healthz")
                return response.status_code == 200
        except:
            return False

# Route discovery helpers
def extract_route_info(openapi_spec: Dict[str, Any]) -> Dict[str, Dict]:
    """Extract route information from OpenAPI spec"""
    routes = {}
    
    if "paths" not in openapi_spec:
        return routes
    
    for path, methods in openapi_spec["paths"].items():
        for method, details in methods.items():
            route_key = f"{method.upper()} {path}"
            routes[route_key] = {
                "path": path,
                "method": method.upper(),
                "summary": details.get("summary", ""),
                "description": details.get("description", ""),
                "tags": details.get("tags", []),
                "parameters": details.get("parameters", []),
                "requestBody": details.get("requestBody", {}),
                "responses": details.get("responses", {})
            }
    
    return routes

def get_schema_from_openapi(openapi_spec: Dict[str, Any], schema_ref: str) -> Dict[str, Any]:
    """Extract schema definition from OpenAPI spec"""
    if not schema_ref.startswith("#/components/schemas/"):
        return {}
    
    schema_name = schema_ref.replace("#/components/schemas/", "")
    components = openapi_spec.get("components", {})
    schemas = components.get("schemas", {})
    
    return schemas.get(schema_name, {})

def build_form_from_schema(schema: Dict[str, Any]) -> Dict[str, Any]:
    """Build form configuration from JSON schema"""
    form_config = {
        "fields": [],
        "required": schema.get("required", [])
    }
    
    properties = schema.get("properties", {})
    
    for field_name, field_schema in properties.items():
        field_type = field_schema.get("type", "string")
        field_title = field_schema.get("title", field_name.replace("_", " ").title())
        field_description = field_schema.get("description", "")
        
        field_config = {
            "name": field_name,
            "title": field_title,
            "type": field_type,
            "description": field_description,
            "required": field_name in form_config["required"]
        }
        
        # Add type-specific configurations
        if field_type == "number" or field_type == "integer":
            field_config["minimum"] = field_schema.get("minimum")
            field_config["maximum"] = field_schema.get("maximum")
            field_config["default"] = field_schema.get("default", 0)
        elif field_type == "string":
            field_config["enum"] = field_schema.get("enum")
            field_config["default"] = field_schema.get("default", "")
        elif field_type == "boolean":
            field_config["default"] = field_schema.get("default", False)
        elif field_type == "array":
            field_config["items"] = field_schema.get("items", {})
            field_config["default"] = field_schema.get("default", [])
        
        form_config["fields"].append(field_config)
    
    return form_config