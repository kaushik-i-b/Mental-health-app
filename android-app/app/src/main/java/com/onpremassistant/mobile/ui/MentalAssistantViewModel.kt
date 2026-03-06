package com.onpremassistant.mobile.ui

import androidx.lifecycle.ViewModel
import androidx.lifecycle.viewModelScope
import com.onpremassistant.mobile.data.MentalAssistantRepository
import kotlinx.coroutines.launch

class MentalAssistantViewModel : ViewModel() {
    private val repository: MentalAssistantRepository = MentalAssistantRepository()

    data class ChatItem(
        val author: String,
        val message: String
    )

    data class UiState(
        val guardianEmail: String = "guardian@example.com",
        val guardianPhone: String = "+15550001234",
        val guardianPassword: String = "secure-pass",
        val guardianToken: String = "",

        val childName: String = "Ari",
        val childAge: String = "10",
        val childLanguageCsv: String = "en,es,hi",
        val childId: String = "",

        val sessionId: String = "",
        val activeLanguage: String = "en",
        val chatInput: String = "",
        val transcriptOverrideInput: String = "",
        val transcriptId: String = "",
        val voiceArtifactUrl: String = "",
        val lastRiskLevel: String = "L0",
        val lastEscalation: Boolean = false,

        val messages: List<ChatItem> = emptyList(),
        val isLoading: Boolean = false,
        val error: String? = null,
        val info: String = ""
    )

    var uiState = androidx.compose.runtime.mutableStateOf(UiState())
        private set

    fun updateGuardianEmail(value: String) = update { copy(guardianEmail = value) }
    fun updateGuardianPhone(value: String) = update { copy(guardianPhone = value) }
    fun updateGuardianPassword(value: String) = update { copy(guardianPassword = value) }
    fun updateChildName(value: String) = update { copy(childName = value) }
    fun updateChildAge(value: String) = update { copy(childAge = value) }
    fun updateChildLanguageCsv(value: String) = update { copy(childLanguageCsv = value) }
    fun updateActiveLanguage(value: String) = update { copy(activeLanguage = value.lowercase()) }
    fun updateChatInput(value: String) = update { copy(chatInput = value) }
    fun updateTranscriptOverride(value: String) = update { copy(transcriptOverrideInput = value) }

    fun registerGuardian() {
        val state = uiState.value
        launchSafely {
            val response = repository.registerGuardian(
                email = state.guardianEmail,
                phone = state.guardianPhone,
                password = state.guardianPassword
            )
            update {
                copy(
                    guardianToken = response.sessionToken,
                    info = "Guardian registered: ${response.guardianAccount.id}",
                    error = null
                )
            }
        }
    }

    fun createChildProfile() {
        val state = uiState.value
        val token = state.guardianToken
        if (token.isBlank()) {
            update { copy(error = "Register guardian first to obtain token.") }
            return
        }

        val age = state.childAge.toIntOrNull()
        if (age == null || age !in 8..12) {
            update { copy(error = "Child age must be between 8 and 12.") }
            return
        }

        val languages = state.childLanguageCsv
            .split(',')
            .map { it.trim().lowercase() }
            .filter { it in setOf("en", "es", "hi") }
            .distinct()

        if (languages.isEmpty()) {
            update { copy(error = "At least one language is required: en, es, hi") }
            return
        }

        launchSafely {
            val response = repository.createChildProfile(
                bearerToken = token,
                displayName = state.childName,
                age = age,
                languages = languages
            )
            update {
                copy(
                    childId = response.childProfile.id,
                    activeLanguage = response.childProfile.preferredLanguages.firstOrNull() ?: "en",
                    info = "Child profile created: ${response.childProfile.id}",
                    error = null
                )
            }
        }
    }

    fun createChatSession() {
        val state = uiState.value
        if (state.guardianToken.isBlank() || state.childId.isBlank()) {
            update { copy(error = "Create guardian and child profile first.") }
            return
        }

        launchSafely {
            val response = repository.createSession(
                bearerToken = state.guardianToken,
                childId = state.childId,
                language = state.activeLanguage
            )
            update {
                copy(
                    sessionId = response.session.id,
                    info = "Chat session created: ${response.session.id}",
                    error = null
                )
            }
        }
    }

    fun sendMessage() {
        val state = uiState.value
        if (state.guardianToken.isBlank() || state.sessionId.isBlank()) {
            update { copy(error = "Create a session before sending messages.") }
            return
        }
        if (state.chatInput.isBlank()) {
            update { copy(error = "Enter a message first.") }
            return
        }

        val outgoing = ChatItem(author = "You", message = state.chatInput)
        update {
            copy(
                messages = messages + outgoing,
                chatInput = ""
            )
        }

        launchSafely {
            val result = repository.sendMessage(
                bearerToken = state.guardianToken,
                sessionId = state.sessionId,
                message = outgoing.message,
                transcriptId = state.transcriptId.ifBlank { null }
            )

            val assistant = ChatItem(author = "Assistant", message = result.finalText)
            update {
                copy(
                    messages = messages + assistant,
                    lastRiskLevel = result.riskLevel,
                    lastEscalation = result.escalated,
                    error = null,
                    info = "Response received. Risk: ${result.riskLevel}"
                )
            }
        }
    }

    fun transcribeVoiceStub() {
        val state = uiState.value
        if (state.guardianToken.isBlank()) {
            update { copy(error = "Register guardian first.") }
            return
        }
        if (state.transcriptOverrideInput.isBlank()) {
            update { copy(error = "Enter transcript text to simulate push-to-talk.") }
            return
        }

        launchSafely {
            val result = repository.transcribeWithOverride(
                bearerToken = state.guardianToken,
                language = state.activeLanguage,
                transcriptOverride = state.transcriptOverrideInput
            )
            update {
                copy(
                    transcriptId = result.id,
                    info = "Transcript ready: ${result.id} (${result.language}, ${"%.2f".format(result.confidence)})",
                    error = null
                )
            }
        }
    }

    fun synthesizeLastAssistantReply() {
        val state = uiState.value
        if (state.guardianToken.isBlank()) {
            update { copy(error = "Register guardian first.") }
            return
        }

        val lastAssistantText = state.messages.lastOrNull { it.author == "Assistant" }?.message.orEmpty()
        if (lastAssistantText.isBlank()) {
            update { copy(error = "No assistant reply available yet.") }
            return
        }

        launchSafely {
            val artifact = repository.synthesizeReply(
                bearerToken = state.guardianToken,
                text = lastAssistantText,
                language = state.activeLanguage,
                voiceProfile = "kid_safe_${state.activeLanguage}_v1"
            )
            update {
                copy(
                    voiceArtifactUrl = artifact.signedUrl,
                    info = "Voice artifact generated: ${artifact.id}",
                    error = null
                )
            }
        }
    }

    private fun launchSafely(block: suspend () -> Unit) {
        update { copy(isLoading = true, error = null) }
        viewModelScope.launch {
            runCatching {
                block()
            }.onFailure { throwable ->
                update { copy(error = throwable.message ?: "Unknown error") }
            }
            update { copy(isLoading = false) }
        }
    }

    private fun update(reducer: UiState.() -> UiState) {
        uiState.value = uiState.value.reducer()
    }
}
