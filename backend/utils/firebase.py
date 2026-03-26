"""
Firebase / Firestore Integration
─────────────────────────────────
Initializes Firebase Admin SDK and provides async CRUD helpers.
Supports both service-account-key auth and project-ID-only mode.

Project: mediagent-x
"""

import asyncio
from typing import Optional, Dict, Any, List
from config.settings import get_settings

_db = None
_initialized = False


def _init_firebase():
    """
    Initialize Firebase Admin SDK (once).

    Priority:
      1. Service account key file (FIREBASE_CREDENTIALS_PATH)
      2. Project ID only (FIREBASE_PROJECT_ID) — works if running
         on GCP or with Application Default Credentials.
    """
    global _db, _initialized
    if _initialized:
        return
    _initialized = True

    settings = get_settings()

    try:
        import firebase_admin
        from firebase_admin import credentials, firestore

        # Check if already initialized
        try:
            firebase_admin.get_app()
        except ValueError:
            cred_path = settings.firebase_credentials_path

            if cred_path:
                # Option 1: Use service account key file
                try:
                    cred = credentials.Certificate(cred_path)
                    firebase_admin.initialize_app(cred)
                    print(f"✅ Firebase initialized with service account: {cred_path}")
                except FileNotFoundError:
                    print(f"⚠️ Service account file not found: {cred_path}")
                    print("   Falling back to project-ID mode...")
                    firebase_admin.initialize_app(options={
                        "projectId": settings.firebase_project_id
                    })
                    print(f"✅ Firebase initialized with project ID: {settings.firebase_project_id}")
            else:
                # Option 2: Use project ID only
                firebase_admin.initialize_app(options={
                    "projectId": settings.firebase_project_id
                })
                print(f"✅ Firebase initialized with project ID: {settings.firebase_project_id}")

        _db = firestore.client()
        print("✅ Firestore client connected.")

    except Exception as e:
        print(f"⚠️ Firebase initialization failed: {e}")
        print("   Firestore will operate in fallback (in-memory) mode.")
        _db = None


def get_db():
    """
    Get the Firestore client.
    Returns None if Firebase is not available.
    """
    _init_firebase()
    return _db


def is_firestore_available() -> bool:
    """Check if Firestore is connected and available."""
    return get_db() is not None


# ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
# CRUD Operations (async wrappers around synchronous SDK)
# ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

async def create_doc(
    collection: str, data: Dict[str, Any], doc_id: Optional[str] = None
) -> Optional[str]:
    """
    Create a document in a Firestore collection.

    Args:
        collection: Collection name (e.g., 'patients', 'consultations').
        data: Document data as dict.
        doc_id: Optional custom document ID. If None, auto-generated.

    Returns:
        Document ID, or None if Firestore unavailable.
    """
    db = get_db()
    if not db:
        return None

    try:
        if doc_id:
            await asyncio.to_thread(
                db.collection(collection).document(doc_id).set, data
            )
            return doc_id
        else:
            _, ref = await asyncio.to_thread(
                db.collection(collection).add, data
            )
            return ref.id
    except Exception as e:
        print(f"❌ Firestore create_doc error [{collection}]: {e}")
        return None


async def get_doc(
    collection: str, doc_id: str
) -> Optional[Dict[str, Any]]:
    """
    Retrieve a single document by ID.

    Returns:
        Document dict with 'id' field, or None if not found.
    """
    db = get_db()
    if not db:
        return None

    try:
        doc = await asyncio.to_thread(
            db.collection(collection).document(doc_id).get
        )
        if doc.exists:
            return {"id": doc.id, **doc.to_dict()}
        return None
    except Exception as e:
        print(f"❌ Firestore get_doc error [{collection}/{doc_id}]: {e}")
        return None


async def update_doc(
    collection: str, doc_id: str, data: Dict[str, Any]
) -> bool:
    """Update fields on an existing document."""
    db = get_db()
    if not db:
        return False

    try:
        await asyncio.to_thread(
            db.collection(collection).document(doc_id).update, data
        )
        return True
    except Exception as e:
        print(f"❌ Firestore update_doc error [{collection}/{doc_id}]: {e}")
        return False


async def get_docs_by_field(
    collection: str, field: str, value: Any, order_by: str = None, limit: int = None
) -> List[Dict[str, Any]]:
    """Query documents by a specific field equality."""
    db = get_db()
    if not db:
        return []

    try:
        def _fetch():
            query = db.collection(collection).where(field, "==", value)
            if order_by:
                from google.cloud.firestore import Query
                query = query.order_by(order_by, direction=Query.DESCENDING)
            if limit:
                query = query.limit(limit)
            return [ {"id": doc.id, **doc.to_dict()} for doc in query.stream() ]

        return await asyncio.to_thread(_fetch)
    except Exception as e:
        print(f"❌ Firestore query error [{collection} where {field}=={value}]: {e}")
        return []


async def delete_doc(collection: str, doc_id: str) -> bool:
    """Delete a document by ID."""
    db = get_db()
    if not db:
        return False

    try:
        await asyncio.to_thread(
            db.collection(collection).document(doc_id).delete
        )
        return True
    except Exception as e:
        print(f"❌ Firestore delete_doc error [{collection}/{doc_id}]: {e}")
        return False


async def query_docs(
    collection: str,
    field: str,
    op: str,
    value: Any,
    limit: int = 50,
) -> List[Dict[str, Any]]:
    """
    Query documents where field matches condition.

    Args:
        collection: Collection name.
        field: Field to filter on.
        op: Operator ('==', '>=', 'in', etc.).
        value: Value to compare.
        limit: Max results.

    Returns:
        List of matching documents.
    """
    db = get_db()
    if not db:
        return []

    try:
        docs = await asyncio.to_thread(
            lambda: list(
                db.collection(collection)
                .where(field, op, value)
                .limit(limit)
                .stream()
            )
        )
        return [{"id": d.id, **d.to_dict()} for d in docs]
    except Exception as e:
        print(f"❌ Firestore query_docs error [{collection}]: {e}")
        return []


async def list_subcollection(
    collection: str, doc_id: str, subcollection: str
) -> List[Dict[str, Any]]:
    """List all documents in a subcollection."""
    db = get_db()
    if not db:
        return []

    try:
        docs = await asyncio.to_thread(
            lambda: list(
                db.collection(collection)
                .document(doc_id)
                .collection(subcollection)
                .stream()
            )
        )
        return [{"id": d.id, **d.to_dict()} for d in docs]
    except Exception as e:
        print(f"❌ Firestore subcollection error: {e}")
        return []
