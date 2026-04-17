"""
Conversational AI Interface Module
Natural language queries and voice support for data interaction
"""
import re
import json
from typing import Dict, List, Optional, Any, Tuple
from dataclasses import dataclass, field
from datetime import datetime
from enum import Enum
import speech_recognition as sr
from gtts import gTTS
import io
import base64


class IntentType(Enum):
    """Types of user intents."""
    QUERY = "query"
    VISUALIZATION = "visualization"
    ANALYSIS = "analysis"
    COMPARISON = "comparison"
    TREND = "trend"
    EXPLANATION = "explanation"
    GREETING = "greeting"
    HELP = "help"
    UNKNOWN = "unknown"


@dataclass
class ConversationContext:
    """Context for multi-turn conversations."""
    user_id: str
    session_id: str
    current_dataset: Optional[str] = None
    previous_queries: List[str] = field(default_factory=list)
    conversation_history: List[Dict] = field(default_factory=list)
    user_preferences: Dict[str, Any] = field(default_factory=dict)
    created_at: datetime = field(default_factory=datetime.now)


@dataclass
class NLQueryResult:
    """Natural language query result."""
    intent: IntentType
    extracted_entities: Dict[str, Any]
    sql_equivalent: Optional[str]
    suggested_visualization: Optional[str]
    confidence: float
    response_text: str
    follow_up_questions: List[str] = field(default_factory=list)


class IntentClassifier:
    """Classify user intent from natural language."""
    
    INTENT_PATTERNS = {
        IntentType.QUERY: [
            r'what|show|tell|get|find|list',
            r'how many|how much|what is|what are',
            r'data|information|records'
        ],
        IntentType.VISUALIZATION: [
            r'chart|graph|plot|visualization|show me|display',
            r'pie|bar|line|scatter|heatmap'
        ],
        IntentType.ANALYSIS: [
            r'analyze|analysis|insights|patterns|trends',
            r'why|explain|reason|cause|factor'
        ],
        IntentType.COMPARISON: [
            r'compare|comparison|versus|vs|difference|between',
            r'more than|less than|higher|lower|better|worse'
        ],
        IntentType.TREND: [
            r'trend|over time|historical|growth|decline',
            r'increasing|decreasing|changing|pattern'
        ],
        IntentType.EXPLANATION: [
            r'what does|how does|why is|what is|explain',
            r'mean|definition|clarify'
        ],
        IntentType.GREETING: [
            r'hello|hi|hey|good morning|good afternoon',
            r'welcome|start|begin'
        ],
        IntentType.HELP: [
            r'help|assist|support|how to|guide',
            r'what can|what should'
        ]
    }
    
    def classify(self, text: str) -> Tuple[IntentType, float]:
        """Classify intent from text."""
        text_lower = text.lower()
        
        scores = {}
        for intent, patterns in self.INTENT_PATTERNS.items():
            score = 0
            for pattern in patterns:
                if re.search(pattern, text_lower):
                    score += 1
            scores[intent] = score / len(patterns) if patterns else 0
        
        best_intent = max(scores, key=scores.get)
        confidence = scores[best_intent]
        
        if confidence == 0:
            return IntentType.UNKNOWN, 0.0
        
        return best_intent, min(confidence, 1.0)


class EntityExtractor:
    """Extract entities from natural language."""
    
    def __init__(self):
        self.dimension_keywords = [
            'by', 'per', 'for each', 'grouped by', 'broken down by'
        ]
        
        self.filter_keywords = [
            'where', 'with', 'having', 'only', 'excluding', 'including'
        ]
        
        self.time_patterns = [
            r'(last|past|previous)\s+(\d+)?\s*(day|week|month|quarter|year)s?',
            r'(this|current)\s+(day|week|month|quarter|year)',
            r'from\s+(.+)\s+to\s+(.+)',
            r'between\s+(.+)\s+and\s+(.+)',
            r'(january|february|march|april|may|june|july|august|september|october|november|december)',
            r'(\d{4})-(\d{4})',
            r'(\d{1,2})/(\d{1,2})/(\d{4})'
        ]
    
    def extract(self, text: str, columns: List[str] = None) -> Dict[str, Any]:
        """Extract entities from text."""
        entities = {
            'metrics': [],
            'dimensions': [],
            'filters': [],
            'time_range': None,
            'sort_by': None,
            'limit': None,
            'aggregation': None
        }
        
        text_lower = text.lower()
        
        # Extract metrics (numeric columns)
        if columns:
            metric_keywords = ['revenue', 'sales', 'amount', 'count', 'total', 'sum', 'average', 'mean']
            for col in columns:
                col_lower = col.lower()
                if col_lower in text_lower:
                    if any(kw in col_lower for kw in metric_keywords):
                        entities['metrics'].append(col)
                    else:
                        entities['dimensions'].append(col)
        
        # Extract dimensions (keywords)
        for keyword in self.dimension_keywords:
            if keyword in text_lower:
                # Look for what comes after the keyword
                pattern = rf'{keyword}\s+(\w+)'
                match = re.search(pattern, text_lower)
                if match:
                    entities['dimensions'].append(match.group(1))
        
        # Extract time range
        for pattern in self.time_patterns:
            match = re.search(pattern, text_lower)
            if match:
                entities['time_range'] = match.group(0)
                break
        
        # Extract filters
        for keyword in self.filter_keywords:
            if keyword in text_lower:
                pattern = rf'{keyword}\s+(.+?)(?:\s+(?:and|or|group|order|show|$))'
                match = re.search(pattern, text_lower)
                if match:
                    entities['filters'].append(match.group(1))
        
        # Extract aggregation
        agg_keywords = {
            'sum': 'sum', 'total': 'sum', 'count': 'count',
            'average': 'mean', 'avg': 'mean', 'mean': 'mean',
            'maximum': 'max', 'max': 'max',
            'minimum': 'min', 'min': 'min'
        }
        for keyword, agg in agg_keywords.items():
            if keyword in text_lower:
                entities['aggregation'] = agg
                break
        
        return entities


class ConversationalEngine:
    """Main conversational AI engine."""
    
    def __init__(self):
        self.intent_classifier = IntentClassifier()
        self.entity_extractor = EntityExtractor()
        self.contexts: Dict[str, ConversationContext] = {}
        self.response_templates = self._load_templates()
    
    def _load_templates(self) -> Dict[IntentType, List[str]]:
        """Load response templates."""
        return {
            IntentType.QUERY: [
                "I'll help you find {metrics} by {dimensions}.",
                "Here are the {metrics} grouped by {dimensions}.",
                "Showing {metrics} for {dimensions}."
            ],
            IntentType.VISUALIZATION: [
                "I'll create a {chart_type} chart for you.",
                "Here's the visualization you requested.",
                "Displaying {metrics} as a {chart_type} chart."
            ],
            IntentType.ANALYSIS: [
                "Let me analyze the data for insights.",
                "Here's what I found from analyzing {metrics}.",
                "The analysis shows interesting patterns in {dimensions}."
            ],
            IntentType.COMPARISON: [
                "I'll compare {dimension1} with {dimension2}.",
                "Here's the comparison you requested.",
                "Comparing {metrics} across different {dimensions}."
            ],
            IntentType.TREND: [
                "Let me show you the trend over {time_range}.",
                "Here's how {metrics} has changed over time.",
                "The trend shows {insight}."
            ],
            IntentType.EXPLANATION: [
                "Let me explain that for you.",
                "Here's what that means:",
                "The answer is: {explanation}"
            ],
            IntentType.GREETING: [
                "Hello! How can I help you with your data today?",
                "Hi there! What would you like to know?",
                "Welcome! I'm ready to help you explore your data."
            ],
            IntentType.HELP: [
                "I can help you with:\n- Querying data\n- Creating visualizations\n- Analyzing trends\n- Comparing metrics",
                "Here's what I can do:\n- Answer questions about your data\n- Create charts and graphs\n- Find insights\n- Explain patterns"
            ]
        }
    
    def process_message(self, message: str,
                       user_id: str,
                       dataset_id: str = None,
                       columns: List[str] = None) -> NLQueryResult:
        """Process natural language message."""
        # Get or create context
        context = self._get_context(user_id)
        
        # Update context
        if dataset_id:
            context.current_dataset = dataset_id
        context.conversation_history.append({
            'role': 'user',
            'content': message,
            'timestamp': datetime.now()
        })
        
        # Classify intent
        intent, confidence = self.intent_classifier.classify(message)
        
        # Extract entities
        entities = self.entity_extractor.extract(message, columns)
        
        # Generate response
        response_text = self._generate_response(intent, entities)
        
        # Generate follow-up questions
        follow_ups = self._generate_follow_ups(intent, entities)
        
        # Build SQL equivalent (conceptual)
        sql = self._build_sql(intent, entities, context.current_dataset)
        
        # Suggest visualization
        viz = self._suggest_visualization(intent, entities)
        
        result = NLQueryResult(
            intent=intent,
            extracted_entities=entities,
            sql_equivalent=sql,
            suggested_visualization=viz,
            confidence=confidence,
            response_text=response_text,
            follow_up_questions=follow_ups
        )
        
        # Update context
        context.previous_queries.append(message)
        context.conversation_history.append({
            'role': 'assistant',
            'content': response_text,
            'timestamp': datetime.now()
        })
        
        return result
    
    def _get_context(self, user_id: str) -> ConversationContext:
        """Get or create conversation context."""
        if user_id not in self.contexts:
            self.contexts[user_id] = ConversationContext(
                user_id=user_id,
                session_id=f"session_{datetime.now().strftime('%Y%m%d%H%M%S')}"
            )
        return self.contexts[user_id]
    
    def _generate_response(self, intent: IntentType,
                          entities: Dict[str, Any]) -> str:
        """Generate natural language response."""
        templates = self.response_templates.get(intent, ["I understand."])
        template = templates[0]  # Use first template
        
        # Fill template
        response = template.format(
            metrics=', '.join(entities.get('metrics', ['data'])),
            dimensions=', '.join(entities.get('dimensions', ['categories'])),
            chart_type='bar',
            time_range=entities.get('time_range', 'the selected period'),
            insight='interesting patterns'
        )
        
        return response
    
    def _generate_follow_ups(self, intent: IntentType,
                           entities: Dict[str, Any]) -> List[str]:
        """Generate follow-up questions."""
        follow_ups = []
        
        if intent == IntentType.QUERY:
            if not entities.get('time_range'):
                follow_ups.append("Would you like to filter by a specific time period?")
            if len(entities.get('dimensions', [])) == 0:
                follow_ups.append("Would you like to group by a specific dimension?")
        
        elif intent == IntentType.VISUALIZATION:
            follow_ups.append("Would you like to see this as a different chart type?")
            follow_ups.append("Should I add any filters?")
        
        elif intent == IntentType.ANALYSIS:
            follow_ups.append("Would you like me to dive deeper into any specific finding?")
        
        return follow_ups[:2]  # Max 2 follow-ups
    
    def _build_sql(self, intent: IntentType,
                  entities: Dict[str, Any],
                  dataset: str) -> Optional[str]:
        """Build SQL-like query from entities."""
        if not dataset:
            return None
        
        metrics = entities.get('metrics', ['*'])
        dimensions = entities.get('dimensions', [])
        
        sql = f"SELECT {', '.join(metrics)}\nFROM {dataset}"
        
        if dimensions:
            sql += f"\nGROUP BY {', '.join(dimensions)}"
        
        if entities.get('time_range'):
            sql += f"\nWHERE date_range = '{entities['time_range']}'"
        
        return sql
    
    def _suggest_visualization(self, intent: IntentType,
                              entities: Dict[str, Any]) -> Optional[str]:
        """Suggest appropriate visualization."""
        metrics = entities.get('metrics', [])
        dimensions = entities.get('dimensions', [])
        
        if intent == IntentType.TREND:
            return 'line'
        elif len(dimensions) == 1 and len(metrics) == 1:
            return 'bar'
        elif len(dimensions) == 2:
            return 'heatmap'
        elif intent == IntentType.COMPARISON:
            return 'grouped_bar'
        else:
            return 'table'


class VoiceInterface:
    """Voice input/output interface."""
    
    def __init__(self, language: str = 'en'):
        self.language = language
        self.recognizer = sr.Recognizer()
    
    def speech_to_text(self, audio_data: bytes = None,
                      timeout: int = 5) -> Dict[str, Any]:
        """Convert speech to text."""
        try:
            if audio_data:
                # Process provided audio
                audio = sr.AudioData(audio_data, 16000, 2)
            else:
                # Record from microphone (not available in web context)
                return {
                    'success': False,
                    'text': None,
                    'error': 'Microphone access not available'
                }
            
            # Use Google Speech Recognition
            text = self.recognizer.recognize_google(
                audio,
                language=self.language
            )
            
            return {
                'success': True,
                'text': text,
                'confidence': 0.9
            }
        
        except sr.UnknownValueError:
            return {
                'success': False,
                'text': None,
                'error': 'Could not understand audio'
            }
        except sr.RequestError as e:
            return {
                'success': False,
                'text': None,
                'error': f'Service error: {e}'
            }
    
    def text_to_speech(self, text: str) -> bytes:
        """Convert text to speech."""
        try:
            tts = gTTS(text=text, lang=self.language[:2], slow=False)
            
            # Save to bytes
            mp3_fp = io.BytesIO()
            tts.write_to_fp(mp3_fp)
            mp3_fp.seek(0)
            
            return mp3_fp.read()
        
        except Exception as e:
            print(f"TTS error: {e}")
            return b''
    
    def text_to_speech_base64(self, text: str) -> str:
        """Convert text to speech and return base64 encoded audio."""
        audio_bytes = self.text_to_speech(text)
        return base64.b64encode(audio_bytes).decode('utf-8')


class ChatbotManager:
    """Manage chatbot sessions."""
    
    def __init__(self):
        self.engine = ConversationalEngine()
        self.voice = VoiceInterface()
        self.active_sessions: Dict[str, Dict] = {}
    
    def start_session(self, user_id: str) -> str:
        """Start new chat session."""
        session_id = f"chat_{datetime.now().strftime('%Y%m%d%H%M%S')}_{user_id}"
        
        self.active_sessions[session_id] = {
            'user_id': user_id,
            'started_at': datetime.now(),
            'messages': []
        }
        
        return session_id
    
    def chat(self, session_id: str, message: str,
            dataset_id: str = None,
            columns: List[str] = None) -> NLQueryResult:
        """Process chat message."""
        session = self.active_sessions.get(session_id)
        if not session:
            raise ValueError("Session not found")
        
        user_id = session['user_id']
        
        # Store message
        session['messages'].append({
            'role': 'user',
            'content': message
        })
        
        # Process
        result = self.engine.process_message(
            message, user_id, dataset_id, columns
        )
        
        # Store response
        session['messages'].append({
            'role': 'assistant',
            'content': result.response_text
        })
        
        return result
    
    def chat_with_voice(self, session_id: str,
                       audio_input: bytes = None,
                       enable_voice_output: bool = True) -> Dict:
        """Chat with voice input/output."""
        # Convert speech to text
        if audio_input:
            stt_result = self.voice.speech_to_text(audio_input)
            if not stt_result['success']:
                return {
                    'success': False,
                    'error': stt_result['error']
                }
            message = stt_result['text']
        else:
            message = "Hello"
        
        # Process
        result = self.chat(session_id, message)
        
        response = {
            'success': True,
            'text_input': message,
            'text_response': result.response_text,
            'intent': result.intent.value,
            'entities': result.extracted_entities,
            'follow_up_questions': result.follow_up_questions
        }
        
        # Generate voice output if requested
        if enable_voice_output:
            audio_b64 = self.voice.text_to_speech_base64(result.response_text)
            response['audio_response'] = audio_b64
        
        return response


# Global instances
conversational_engine = ConversationalEngine()
chatbot_manager = ChatbotManager()


# Convenience functions
def chat_with_data(message: str, user_id: str = "user",
                   dataset_id: str = None) -> NLQueryResult:
    """Quick function to chat with data."""
    session_id = chatbot_manager.start_session(user_id)
    return chatbot_manager.chat(session_id, message, dataset_id)


def ask_data(question: str, columns: List[str]) -> Dict[str, Any]:
    """Quick natural language query."""
    result = conversational_engine.process_message(
        question, "user", columns=columns
    )
    
    return {
        'intent': result.intent.value,
        'entities': result.extracted_entities,
        'sql': result.sql_equivalent,
        'response': result.response_text,
        'follow_ups': result.follow_up_questions
    }
