'''Prune rooms that have had no items for seven days.

Lazy by design, no timer: each room event calls prune_expired(). It deletes only rooms whose
empty marker is at least EMPTY_ROOM_TTL old and that hold no items. Each deletion is logged by room id.
'''
import logging
from datetime import timedelta

logger = logging.getLogger(__name__)

EMPTY_ROOM_TTL = timedelta(days=7)

_SCHEMA = (
    'CREATE TABLE IF NOT EXISTS room_prune_marker ('
    ' room_id INTEGER PRIMARY KEY,'
    ' empty_since TEXT NOT NULL)'
)


async def ensure_schema(db) -> None:
    await db.execute(_SCHEMA)


async def mark_empty(db, room_id: int, now) -> None:
    '''Start the clock for a room that has no items. Keeps an existing marker. Caller commits.'''
    await ensure_schema(db)
    await db.execute(
        'INSERT OR IGNORE INTO room_prune_marker (room_id, empty_since) VALUES (?, ?)',
        (room_id, now.isoformat()),
    )


async def clear_marker(db, room_id: int) -> None:
    '''Stop the clock: the room has an item again. Caller commits.'''
    await ensure_schema(db)
    await db.execute('DELETE FROM room_prune_marker WHERE room_id = ?', (room_id,))


async def prune_expired(db, now) -> list:
    '''Delete empty rooms whose marker is at least EMPTY_ROOM_TTL old. Returns the deleted room ids.

    On failure the exception is logged and not raised; markers stay, so the next room event retries.
    '''
    cutoff = (now - EMPTY_ROOM_TTL).isoformat()
    try:
        await ensure_schema(db)
        # Empty rooms with no marker (emptied before this module existed) start their clock now.
        await db.execute(
            'INSERT OR IGNORE INTO room_prune_marker (room_id, empty_since) '
            'SELECT r.id, ? FROM rooms r '
            'WHERE NOT EXISTS (SELECT 1 FROM items i WHERE i.room_id = r.id)',
            (now.isoformat(),),
        )
        candidates = await (
            await db.execute(
                'SELECT m.room_id FROM room_prune_marker m '
                'WHERE m.empty_since <= ? '
                'AND NOT EXISTS (SELECT 1 FROM items i WHERE i.room_id = m.room_id)',
                (cutoff,),
            )
        ).fetchall()
        deleted = []
        for row in candidates:
            room_id = row[0]
            cursor = await db.execute(
                'DELETE FROM rooms WHERE id = ? '
                'AND NOT EXISTS (SELECT 1 FROM items i WHERE i.room_id = ?)',
                (room_id, room_id),
            )
            await db.execute('DELETE FROM room_prune_marker WHERE room_id = ?', (room_id,))
            if cursor.rowcount > 0:
                logger.info('pruned empty room %s', room_id)
                deleted.append(room_id)
        await db.commit()
        return deleted
    except Exception:
        logger.exception('room prune failed; the next room event will retry')
        await db.rollback()
        return []
