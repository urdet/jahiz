from typing import Protocol
class DarijaTranscriber(Protocol):
    """Future adapter: returns text for human confirmation; never reports safety automatically."""
    def transcribe(self,audio:bytes,media_type:str)->str: ...
class UnconfiguredTranscriber:
    def transcribe(self,audio:bytes,media_type:str)->str:
        raise NotImplementedError('Transcription darija non configurée. Utiliser la déclaration guidée.')
