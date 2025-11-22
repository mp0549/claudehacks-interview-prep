import requests
import os
import json

class TavusService:
    def __init__(self, api_key):
        self.api_key = api_key
        self.base_url = "https://tavusapi.com/v2"
        self.headers = {
            "x-api-key": api_key,
            "Content-Type": "application/json"
        }

    def list_replicas(self):
        """List all available replicas for the account"""
        try:
            response = requests.get(
                f"{self.base_url}/replicas",
                headers=self.headers
            )
            response.raise_for_status()
            return response.json()
        except requests.exceptions.RequestException as e:
            print(f"Error fetching replicas: {e}")
            if hasattr(e, 'response') and e.response is not None:
                print(f"Response: {e.response.text}")
            return {"replicas": []}

    def create_conversation(self, resume, job_description, replica_id=None):
        """
        Create a conversational video interview with Tavus

        Args:
            resume: The candidate's resume text
            job_description: The job description
            replica_id: Optional specific replica/persona ID to use (defaults to first available)

        Returns:
            dict: Conversation details including conversation_url
        """

        # Use specific replica_id if not provided
        if not replica_id:
            replica_id = "r13e554ebaa3"  # Default to specified replica

        # Build a shorter, simpler context for the AI interviewer
        context = f"""You are a professional interviewer. Conduct a brief interview with the candidate.

Resume: {resume[:500]}...

Job: {job_description[:300]}...

Ask 3-5 relevant questions about their experience and skills. Be friendly and professional."""

        # Build minimal payload - try without persona_id first
        payload = {
            "replica_id": replica_id,
            "conversation_name": "Interview"
        }

        # Only add context if it's not too long
        if len(context) < 2000:
            payload["conversational_context"] = context

        # Log payload for debugging
        print(f"Creating conversation with payload keys: {list(payload.keys())}")
        print(f"Replica ID: {replica_id}")

        try:
            response = requests.post(
                f"{self.base_url}/conversations",
                headers=self.headers,
                json=payload
            )
            response.raise_for_status()
            return response.json()
        except requests.exceptions.RequestException as e:
            error_msg = str(e)
            if hasattr(e, 'response') and e.response is not None:
                try:
                    error_detail = e.response.json()
                    error_msg = f"{e.response.status_code} - {error_detail}"
                    print(f"Tavus API Error: {error_detail}")
                except:
                    error_msg = f"{e.response.status_code} - {e.response.text}"
                    print(f"Tavus API Error: {e.response.text}")
            raise Exception(f"Failed to create video interview: {error_msg}")

    def get_conversation_details(self, conversation_id):
        """Get details about a specific conversation"""
        try:
            response = requests.get(
                f"{self.base_url}/conversations/{conversation_id}",
                headers=self.headers
            )
            response.raise_for_status()
            return response.json()
        except requests.exceptions.RequestException as e:
            print(f"Error fetching conversation details: {e}")
            raise Exception(f"Failed to fetch conversation details: {str(e)}")

    def end_conversation(self, conversation_id):
        """End a conversation"""
        try:
            response = requests.delete(
                f"{self.base_url}/conversations/{conversation_id}",
                headers=self.headers
            )
            response.raise_for_status()
            return {"status": "ended"}
        except requests.exceptions.RequestException as e:
            print(f"Error ending conversation: {e}")
            raise Exception(f"Failed to end conversation: {str(e)}")

    def get_recording(self, conversation_id):
        """Get recording URL for a completed conversation"""
        try:
            conversation = self.get_conversation_details(conversation_id)
            if 'recording_url' in conversation:
                return conversation['recording_url']
            return None
        except Exception as e:
            print(f"Error fetching recording: {e}")
            return None

    def get_transcript(self, conversation_id):
        """Get transcript for a completed conversation"""
        try:
            conversation = self.get_conversation_details(conversation_id)
            if 'transcript' in conversation:
                return conversation['transcript']
            return None
        except Exception as e:
            print(f"Error fetching transcript: {e}")
            return None
