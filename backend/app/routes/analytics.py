"""
Analytics endpoints
"""
from fastapi import APIRouter, HTTPException
from pydantic import BaseModel
from typing import Optional, Dict
import json
from datetime import datetime, timedelta

from app.core.database import get_db

router = APIRouter()


class AnalyticsEvent(BaseModel):
    event_type: str
    document_id: Optional[int] = None
    session_id: Optional[str] = None
    metadata: Optional[Dict] = None


@router.post("/event")
async def log_event(event: AnalyticsEvent):
    """Log an analytics event"""
    try:
        db = get_db()
        cursor = db.cursor()
        
        cursor.execute("""
            INSERT INTO analytics (event_type, document_id, session_id, metadata)
            VALUES (?, ?, ?, ?)
        """, (
            event.event_type,
            event.document_id,
            event.session_id,
            json.dumps(event.metadata) if event.metadata else None
        ))
        
        db.commit()
        db.close()
        
        return {"message": "Event logged successfully"}
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@router.get("/stats")
async def get_analytics_stats(
    days: int = 30,
    event_type: Optional[str] = None
):
    """Get analytics statistics"""
    try:
        db = get_db()
        cursor = db.cursor()
        
        start_date = (datetime.now() - timedelta(days=days)).isoformat()
        
        query = """
            SELECT event_type, COUNT(*) as count
            FROM analytics
            WHERE created_at >= ?
        """
        params = [start_date]
        
        if event_type:
            query += " AND event_type = ?"
            params.append(event_type)
        
        query += " GROUP BY event_type"
        
        cursor.execute(query, params)
        rows = cursor.fetchall()
        
        stats = {}
        for row in rows:
            stats[row[0]] = row[1]
        
        # Get document usage stats
        cursor.execute("""
            SELECT document_id, COUNT(*) as usage_count
            FROM analytics
            WHERE document_id IS NOT NULL AND created_at >= ?
            GROUP BY document_id
            ORDER BY usage_count DESC
            LIMIT 10
        """, (start_date,))
        
        doc_rows = cursor.fetchall()
        top_documents = [
            {"document_id": row[0], "usage_count": row[1]}
            for row in doc_rows
        ]
        
        # Get daily activity
        cursor.execute("""
            SELECT DATE(created_at) as date, COUNT(*) as count
            FROM analytics
            WHERE created_at >= ?
            GROUP BY DATE(created_at)
            ORDER BY date DESC
        """, (start_date,))
        
        daily_rows = cursor.fetchall()
        daily_activity = [
            {"date": row[0], "count": row[1]}
            for row in daily_rows
        ]
        
        db.close()
        
        return {
            "period_days": days,
            "event_counts": stats,
            "top_documents": top_documents,
            "daily_activity": daily_activity
        }
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

