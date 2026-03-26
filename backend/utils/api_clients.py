"""
API Clients
───────────
Part of MediAgent-X multi-agent healthcare system.
Robust asynchronous wrappers for OpenFDA and MedlinePlus.
"""

import httpx
import asyncio
from typing import Dict, Any, List, Optional
from config.settings import get_settings


class OpenFDAClient:
    """Wrapper for OpenFDA API (Drug Adverse Events & Labels)."""

    BASE_URL = "https://api.fda.gov/drug"

    def __init__(self):
        self.settings = get_settings()
        self.api_key = self.settings.openfda_api_key

    async def get_adverse_effects(self, generic_name: str, limit: int = 5) -> List[str]:
        """Fetch top adverse effects for a given generic drug name."""
        url = f"{self.BASE_URL}/event.json"
        
        # OpenFDA requires specific searching syntax. We search patient.drug.medicinalproduct
        query = f'patient.drug.medicinalproduct:"{generic_name}"'
        
        params = {
            "search": query,
            "count": "patient.reaction.reactionmeddrapt.exact",
            "limit": limit
        }
        
        if self.api_key:
            params["api_key"] = self.api_key

        try:
            async with httpx.AsyncClient(timeout=10.0) as client:
                response = await client.get(url, params=params)
                
                if response.status_code == 404:
                    return [] # No records found
                    
                response.raise_for_status()
                data = response.json()
                
                effects = []
                for result in data.get("results", []):
                    term = result.get("term", "").lower()
                    if term:
                        effects.append(term)
                
                return effects
                
        except Exception as e:
            print(f"OpenFDA API Error (Adverse Effects - {generic_name}): {str(e)}")
            return []

    async def get_drug_warnings(self, generic_name: str) -> List[str]:
        """Fetch boxed warnings and general warnings from FDA drug labels."""
        url = f"{self.BASE_URL}/label.json"
        
        query = f'openfda.generic_name:"{generic_name}"'
        params = {
            "search": query,
            "limit": 1
        }
        
        if self.api_key:
            params["api_key"] = self.api_key

        try:
            async with httpx.AsyncClient(timeout=10.0) as client:
                response = await client.get(url, params=params)
                
                if response.status_code == 404:
                    return []
                    
                response.raise_for_status()
                data = response.json()
                
                results = data.get("results", [])
                if not results:
                    return []
                    
                label = results[0]
                warnings = []
                
                # Extract boxed warnings if present
                boxed = label.get("boxed_warning", [])
                if boxed:
                    warnings.extend(boxed)
                else:
                    # Fallback to general warnings
                    general = label.get("warnings", [])
                    if general:
                        warnings.extend(general[:1]) # Top warning paragraph
                        
                return warnings
                
        except Exception as e:
            print(f"OpenFDA API Error (Warnings - {generic_name}): {str(e)}")
            return []


class MedlinePlusClient:
    """Wrapper for MedlinePlus Connect API (Condition/Disease info)."""

    # MedlinePlus Connect Web Service (ICD-10 or SNOMED CT lookup)
    # For keyword searches without codes, we use the general search API
    BASE_URL = "https://wsearch.nlm.nih.gov/ws/query"

    async def get_condition_details(self, condition_name: str) -> Dict[str, str]:
        """
        Fetch summary information for a specific medical condition.
        Returns a dictionary with 'summary' and 'source_url'.
        """
        params = {
            "db": "healthTopics",
            "term": condition_name,
            "retmode": "json" # Note: MedlinePlus primarily returns XML, but we can try JSON if supported, otherwise fallback to parsing XML. Actually, healthTopics query returns XML. We will parse the raw snippet as a fallback.
        }

        try:
            async with httpx.AsyncClient(timeout=10.0) as client:
                response = await client.get(self.BASE_URL, params=params)
                response.raise_for_status()
                
                # The response is XML. We'll extract the first document snippet using string splitting
                # since we want to avoid heavy XML parsing libraries if possible, or we could just use
                # the MedlinePlus Connect API which takes ICD codes. Since we have text strings, we'll
                # use basic text extraction from the XML response.
                xml_data = response.text
                
                summary = ""
                url = ""
                
                # Very basic XML extraction for <snippet> and <url>
                if "<document" in xml_data:
                    # Extract URL
                    url_start = xml_data.find('url="') + 5
                    if url_start > 4: # found
                        url_end = xml_data.find('"', url_start)
                        url = xml_data[url_start:url_end]
                        
                    # Extract snippet
                    snippet_start = xml_data.find('<content name="snippet">') + 24
                    if snippet_start > 23: # found
                        snippet_end = xml_data.find('</content>', snippet_start)
                        summary_raw = xml_data[snippet_start:snippet_end]
                        # Clean up basic HTML tags
                        summary = summary_raw.replace('<span class="wsearch-hit">', '').replace('</span>', '')
                
                return {
                    "summary": summary if summary else f"Condition details unavailable for {condition_name}.",
                    "source_url": url if url else "https://medlineplus.gov/"
                }
                
        except Exception as e:
            print(f"MedlinePlus API Error ({condition_name}): {str(e)}")
            return {
                "summary": "API request failed.",
                "source_url": ""
            }
