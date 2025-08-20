"""
Session Lookup Table
Links two session IDs (from different sources) and allows bi-directional lookup.
Stores as a list of (id1, id2) tuples to support many entries and potential duplicates.
"""

from typing import Optional, List, Tuple

class SessionLookupTable:
    def __init__(self):
        # List of tuple pairs (id1, id2)
        self._pairs: List[Tuple[str, str]] = []

    def link(self, id1: str, id2: str):
        """
        Link two session identifiers together. Allows duplicates.
        """
        self._pairs.append((id1, id2))

    def lookup_by_first(self, id1: str) -> Optional[str]:
        """
        Given id1, get the first paired id2 (if exists).
        """
        for i1, i2 in self._pairs:
            if i1 == id1:
                return i2
        return None

    def lookup_by_second(self, id2: str) -> Optional[str]:
        """
        Given id2, get the first paired id1 (if exists).
        """
        for i1, i2 in self._pairs:
            if i2 == id2:
                return i1
        return None

    def unlink(self, id1: str = None, id2: str = None):
        """
        Remove all (id1, id2) pairs matching id1 or id2.
        Either id1 or id2 must be provided.
        """
        new_pairs = []
        for i1, i2 in self._pairs:
            if id1 and i1 == id1:
                continue
            if id2 and i2 == id2:
                continue
            new_pairs.append((i1, i2))
        self._pairs = new_pairs

    def all_pairs(self) -> List[Tuple[str, str]]:
        """
        Return all session ID pairs.
        """
        return list(self._pairs)
    
    def create_session(self) -> str:
        """
        Create a new session ID. This is a placeholder for actual session creation logic.
        Returns a new unique session ID.
        """
        import uuid
        new_session_id = str(uuid.uuid4())
        self._pairs.append((new_session_id, new_session_id))
        return new_session_id

# Singleton instance, import and use directly
session_lookup_table = SessionLookupTable()
