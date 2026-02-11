"""
Unit Tests for CustomizationInterviewAgent
Tests all core functionality including session management, answer processing, and sequential flow.
"""
import sys
import pytest
import asyncio
from pathlib import Path
from unittest.mock import Mock, patch, AsyncMock

# Add parent directory to path
sys.path.insert(0, str(Path(__file__).parent.parent))

from app.agents.customization_interview_agent import (
    CustomizationInterviewAgent,
    SessionNotFoundException,
    InvalidQuestionException,
    TranscriptionException,
    InsufficientAnswersException
)


@pytest.fixture
def agent():
    """Create agent instance for testing."""
    return CustomizationInterviewAgent()


@pytest.fixture
def mock_stt_high_confidence():
    """Mock STT result with high confidence."""
    return {
        'text': 'यह राधा को मानसून में दिखाता है',
        'confidence': 0.92
    }


@pytest.fixture
def mock_stt_low_confidence():
    """Mock STT result with low confidence."""
    return {
        'text': 'unclear audio',
        'confidence': 0.45
    }


class TestInitializeSession:
    """Test session initialization."""
    
    @pytest.mark.asyncio
    async def test_initialize_hindi_session(self, agent):
        """Test creating a new Hindi interview session."""
        result = await agent.initialize_session(language='hi', artisan_id='test_artisan_1')
        
        assert result['language'] == 'hi'
        assert result['total_questions'] == 5
        assert 'session_id' in result
        assert result['session_id'].startswith('interview_')
        
        # Check first question
        assert result['current_question']['index'] == 0
        assert result['current_question']['id'] == 'subject_matter'
        assert 'text_native' in result['current_question']
        assert 'text_english' in result['current_question']
        assert result['current_question']['audio_url'] == '/audio/questions/hi_subject_matter.mp3'
    
    @pytest.mark.asyncio
    async def test_initialize_kannada_session(self, agent):
        """Test creating a new Kannada interview session."""
        result = await agent.initialize_session(language='kn', artisan_id='test_artisan_2')
        
        assert result['language'] == 'kn'
        assert result['current_question']['audio_url'] == '/audio/questions/kn_subject_matter.mp3'
    
    @pytest.mark.asyncio
    async def test_initialize_invalid_language(self, agent):
        """Test that invalid language raises ValueError."""
        with pytest.raises(ValueError, match="Invalid language"):
            await agent.initialize_session(language='en')
    
    @pytest.mark.asyncio
    async def test_initialize_without_artisan_id(self, agent):
        """Test creating session without artisan ID."""
        result = await agent.initialize_session(language='hi')
        
        assert 'session_id' in result
        assert result['language'] == 'hi'


class TestProcessAnswer:
    """Test answer processing with confidence validation."""
    
    @pytest.mark.asyncio
    async def test_process_answer_high_confidence(self, agent, mock_stt_high_confidence):
        """Test processing answer with high confidence (>= 0.70)."""
        # Initialize session
        session = await agent.initialize_session(language='hi')
        session_id = session['session_id']
        
        # Create mock audio file
        audio_path = "test_audio.mp3"
        Path(audio_path).touch()
        
        try:
            # Mock STT service
            with patch.object(agent.conversation_agent.stt_service, 'transcribe', return_value=mock_stt_high_confidence):
                # Mock translation
                with patch.object(agent, '_translate_answer', return_value="This shows Radha in the monsoon"):
                    result = await agent.process_answer(
                        session_id=session_id,
                        question_id='subject_matter',
                        audio_file_path=audio_path
                    )
            
            # Verify success
            assert result['status'] == 'success'
            assert result['transcription']['native'] == 'यह राधा को मानसून में दिखाता है'
            assert result['transcription']['confidence'] == 0.92
            assert result['translation']['english'] == "This shows Radha in the monsoon"
            
            # Verify next question is returned
            assert result['next_question'] is not None
            assert result['next_question']['index'] == 1
            assert result['next_question']['id'] == 'special_technique'
        
        finally:
            # Cleanup
            if Path(audio_path).exists():
                Path(audio_path).unlink()
    
    @pytest.mark.asyncio
    async def test_process_answer_low_confidence_retry(self, agent, mock_stt_low_confidence):
        """Test that low confidence triggers retry request."""
        # Initialize session
        session = await agent.initialize_session(language='hi')
        session_id = session['session_id']
        
        audio_path = "test_audio_low.mp3"
        Path(audio_path).touch()
        
        try:
            # Mock STT with low confidence
            with patch.object(agent.conversation_agent.stt_service, 'transcribe', return_value=mock_stt_low_confidence):
                result = await agent.process_answer(
                    session_id=session_id,
                    question_id='subject_matter',
                    audio_file_path=audio_path
                )
            
            # Verify retry required
            assert result['status'] == 'retry_required'
            assert result['error'] == 'low_confidence'
            assert result['confidence'] == 0.45
            assert 'message' in result
            
            # Verify question index was NOT incremented
            from app.database.interview_db import get_interview_session
            updated_session = get_interview_session(session_id)
            assert updated_session['current_question_index'] == 0  # Still on first question
        
        finally:
            if Path(audio_path).exists():
                Path(audio_path).unlink()
    
    @pytest.mark.asyncio
    async def test_process_answer_invalid_session(self, agent):
        """Test that invalid session raises exception."""
        with pytest.raises(SessionNotFoundException):
            await agent.process_answer(
                session_id='invalid_session_id',
                question_id='subject_matter',
                audio_file_path='test.mp3'
            )
    
    @pytest.mark.asyncio
    async def test_process_answer_wrong_question(self, agent, mock_stt_high_confidence):
        """Test that wrong question ID raises exception."""
        session = await agent.initialize_session(language='hi')
        session_id = session['session_id']
        
        audio_path = "test_audio_wrong.mp3"
        Path(audio_path).touch()
        
        try:
            with patch.object(agent.conversation_agent.stt_service, 'transcribe', return_value=mock_stt_high_confidence):
                # Try to answer question 2 when on question 1
                with pytest.raises(InvalidQuestionException, match="Question mismatch"):
                    await agent.process_answer(
                        session_id=session_id,
                        question_id='special_technique',  # Wrong question
                        audio_file_path=audio_path
                    )
        finally:
            if Path(audio_path).exists():
                Path(audio_path).unlink()
    
    @pytest.mark.asyncio
    async def test_process_last_question_returns_none(self, agent, mock_stt_high_confidence):
        """Test that processing the last question returns next_question as None."""
        session = await agent.initialize_session(language='hi')
        session_id = session['session_id']
        
        # Fast-forward to last question by updating index
        from app.database.interview_db import update_session_question_index
        update_session_question_index(session_id, 4)  # Last question index
        
        audio_path = "test_audio_last.mp3"
        Path(audio_path).touch()
        
        try:
            with patch.object(agent.conversation_agent.stt_service, 'transcribe', return_value=mock_stt_high_confidence):
                with patch.object(agent, '_translate_answer', return_value="Translation"):
                    result = await agent.process_answer(
                        session_id=session_id,
                        question_id='unique_elements',  # Last question
                        audio_file_path=audio_path
                    )
            
            # Verify success but no next question
            assert result['status'] == 'success'
            assert result['next_question'] is None
        
        finally:
            if Path(audio_path).exists():
                Path(audio_path).unlink()


class TestCompleteInterview:
    """Test interview completion."""
    
    @pytest.mark.asyncio
    async def test_complete_interview_success(self, agent, mock_stt_high_confidence):
        """Test completing interview with sufficient answers."""
        # Initialize and answer 3 questions
        session = await agent.initialize_session(language='hi')
        session_id = session['session_id']
        
        questions = ['subject_matter', 'special_technique', 'time_investment']
        
        for i, question_id in enumerate(questions):
            audio_path = f"test_audio_{i}.mp3"
            Path(audio_path).touch()
            
            try:
                with patch.object(agent.conversation_agent.stt_service, 'transcribe', return_value=mock_stt_high_confidence):
                    with patch.object(agent, '_translate_answer', return_value=f"Translation {i}"):
                        await agent.process_answer(
                            session_id=session_id,
                            question_id=question_id,
                            audio_file_path=audio_path
                        )
            finally:
                if Path(audio_path).exists():
                    Path(audio_path).unlink()
        
        # Complete interview
        result = await agent.complete_interview(session_id)
        
        assert result['status'] == 'completed'
        assert result['session_id'] == session_id
        assert result['answers_count'] == 3
        assert 'customization_data' in result
        assert 'subject_matter' in result['customization_data']
        assert 'completed_at' in result
    
    @pytest.mark.asyncio
    async def test_complete_interview_insufficient_answers(self, agent, mock_stt_high_confidence):
        """Test that completing with < 3 answers raises exception."""
        # Initialize and answer only 2 questions
        session = await agent.initialize_session(language='hi')
        session_id = session['session_id']
        
        questions = ['subject_matter', 'special_technique']
        
        for i, question_id in enumerate(questions):
            audio_path = f"test_audio_insuf_{i}.mp3"
            Path(audio_path).touch()
            
            try:
                with patch.object(agent.conversation_agent.stt_service, 'transcribe', return_value=mock_stt_high_confidence):
                    with patch.object(agent, '_translate_answer', return_value=f"Translation {i}"):
                        await agent.process_answer(
                            session_id=session_id,
                            question_id=question_id,
                            audio_file_path=audio_path
                        )
            finally:
                if Path(audio_path).exists():
                    Path(audio_path).unlink()
        
        # Try to complete with only 2 answers
        with pytest.raises(InsufficientAnswersException, match="Insufficient answers"):
            await agent.complete_interview(session_id)


class TestGetCurrentQuestion:
    """Test getting current question for resume capability."""
    
    @pytest.mark.asyncio
    async def test_get_current_question_initial(self, agent):
        """Test getting current question at start of interview."""
        session = await agent.initialize_session(language='hi')
        session_id = session['session_id']
        
        result = await agent.get_current_question(session_id)
        
        assert result['session_id'] == session_id
        assert result['status'] == 'in_progress'
        assert result['progress']['current'] == 0
        assert result['progress']['total'] == 5
        assert result['progress']['answered'] == 0
        assert result['current_question']['index'] == 0
        assert result['current_question']['id'] == 'subject_matter'
    
    @pytest.mark.asyncio
    async def test_get_current_question_mid_interview(self, agent, mock_stt_high_confidence):
        """Test getting current question after answering some questions."""
        session = await agent.initialize_session(language='hi')
        session_id = session['session_id']
        
        # Answer first question
        audio_path = "test_audio_mid.mp3"
        Path(audio_path).touch()
        
        try:
            with patch.object(agent.conversation_agent.stt_service, 'transcribe', return_value=mock_stt_high_confidence):
                with patch.object(agent, '_translate_answer', return_value="Translation"):
                    await agent.process_answer(
                        session_id=session_id,
                        question_id='subject_matter',
                        audio_file_path=audio_path
                    )
        finally:
            if Path(audio_path).exists():
                Path(audio_path).unlink()
        
        # Get current question
        result = await agent.get_current_question(session_id)
        
        assert result['progress']['current'] == 1
        assert result['progress']['answered'] == 1
        assert result['current_question']['index'] == 1
        assert result['current_question']['id'] == 'special_technique'


class TestHelperMethods:
    """Test helper methods."""
    
    def test_get_audio_url(self, agent):
        """Test audio URL construction."""
        url = agent._get_audio_url('subject_matter', 'hi')
        assert url == '/audio/questions/hi_subject_matter.mp3'
        
        url = agent._get_audio_url('special_technique', 'kn')
        assert url == '/audio/questions/kn_special_technique.mp3'
    
    @pytest.mark.asyncio
    async def test_translate_answer(self, agent):
        """Test context-aware translation."""
        with patch.object(agent.conversation_agent.llm_router, 'generate_with_fallback') as mock_llm:
            mock_llm.return_value = ({'text': 'This shows Radha in the monsoon'}, None, None)
            
            result = await agent._translate_answer(
                native_text='यह राधा को मानसून में दिखाता है',
                language='hi',
                question_context='What is depicted in this painting?'
            )
            
            assert result == 'This shows Radha in the monsoon'
            
            # Verify LLM was called with context
            call_args = mock_llm.call_args
            assert 'What is depicted in this painting?' in call_args.kwargs['prompt']
            assert 'यह राधा को मानसून में दिखाता है' in call_args.kwargs['prompt']


class TestSequentialEnforcement:
    """Test that sequential processing is enforced."""
    
    @pytest.mark.asyncio
    async def test_cannot_skip_questions(self, agent, mock_stt_high_confidence):
        """Test that questions must be answered in order."""
        session = await agent.initialize_session(language='hi')
        session_id = session['session_id']
        
        audio_path = "test_skip.mp3"
        Path(audio_path).touch()
        
        try:
            # Try to answer question 3 without answering 1 and 2
            with patch.object(agent.conversation_agent.stt_service, 'transcribe', return_value=mock_stt_high_confidence):
                with pytest.raises(InvalidQuestionException):
                    await agent.process_answer(
                        session_id=session_id,
                        question_id='time_investment',  # Question 3
                        audio_file_path=audio_path
                    )
        finally:
            if Path(audio_path).exists():
                Path(audio_path).unlink()


if __name__ == "__main__":
    # Run tests
    pytest.main([__file__, '-v', '--tb=short'])
