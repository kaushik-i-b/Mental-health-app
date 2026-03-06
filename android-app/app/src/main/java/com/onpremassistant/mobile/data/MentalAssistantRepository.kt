package com.onpremassistant.mobile.data

import com.google.gson.Gson
import com.google.gson.JsonObject
import com.onpremassistant.mobile.BuildConfig
import kotlinx.coroutines.Dispatchers
import kotlinx.coroutines.withContext
import okhttp3.MediaType.Companion.toMediaType
import okhttp3.MultipartBody
import okhttp3.OkHttpClient
import okhttp3.RequestBody.Companion.toRequestBody
import okhttp3.logging.HttpLoggingInterceptor
import retrofit2.Retrofit
import retrofit2.converter.gson.GsonConverterFactory
import java.util.Locale

class MentalAssistantRepository {
    private val gson = Gson()

    private val apiService: ApiService by lazy {
        val logger = HttpLoggingInterceptor().apply {
            level = HttpLoggingInterceptor.Level.BASIC
        }

        val client = OkHttpClient.Builder()
            .addInterceptor(logger)
            .build()

        Retrofit.Builder()
            .baseUrl(BuildConfig.BASE_URL)
            .client(client)
            .addConverterFactory(GsonConverterFactory.create())
            .build()
            .create(ApiService::class.java)
    }

    suspend fun registerGuardian(email: String, phone: String, password: String): RegisterGuardianResponse {
        return withContext(Dispatchers.IO) {
            apiService.registerGuardian(RegisterGuardianRequest(email, phone, password))
        }
    }

    suspend fun createChildProfile(
        bearerToken: String,
        displayName: String,
        age: Int,
        languages: List<String>
    ): CreateChildProfileResponse {
        return withContext(Dispatchers.IO) {
            apiService.createChildProfile(
                authorization = bearer(bearerToken),
                request = CreateChildProfileRequest(
                    displayName = displayName,
                    age = age,
                    preferredLanguages = languages
                )
            )
        }
    }

    suspend fun createSession(
        bearerToken: String,
        childId: String,
        language: String
    ): CreateChatSessionResponse {
        return withContext(Dispatchers.IO) {
            apiService.createChatSession(
                authorization = bearer(bearerToken),
                request = CreateChatSessionRequest(
                    childId = childId,
                    language = language.lowercase(Locale.US)
                )
            )
        }
    }

    suspend fun sendMessage(
        bearerToken: String,
        sessionId: String,
        message: String,
        transcriptId: String?
    ): ParsedChatResult {
        return withContext(Dispatchers.IO) {
            val response = apiService.streamChatMessage(
                authorization = bearer(bearerToken),
                request = ChatMessageRequest(
                    sessionId = sessionId,
                    text = message,
                    voiceTranscriptId = transcriptId
                )
            )

            val body = response.body()?.string().orEmpty()
            parseSseBody(body)
        }
    }

    suspend fun transcribeWithOverride(
        bearerToken: String,
        language: String,
        transcriptOverride: String
    ): TranscriptResult {
        return withContext(Dispatchers.IO) {
            val audioBytes = "RIFF_FAKE_AUDIO".toByteArray()
            val audioPart = MultipartBody.Part.createFormData(
                name = "audio",
                filename = "voice.wav",
                body = audioBytes.toRequestBody("audio/wav".toMediaType())
            )

            apiService.transcribeAudio(
                authorization = bearer(bearerToken),
                audio = audioPart,
                languageHint = language.toRequestBody("text/plain".toMediaType()),
                transcriptOverride = transcriptOverride.toRequestBody("text/plain".toMediaType())
            )
        }
    }

    suspend fun synthesizeReply(
        bearerToken: String,
        text: String,
        language: String,
        voiceProfile: String
    ): SpeechArtifact {
        return withContext(Dispatchers.IO) {
            apiService.synthesizeSpeech(
                authorization = bearer(bearerToken),
                request = VoiceSynthesisRequest(text = text, language = language, voiceProfile = voiceProfile)
            )
        }
    }

    private fun bearer(token: String): String = "Bearer $token"

    private fun parseSseBody(body: String): ParsedChatResult {
        var currentEvent = ""
        var finalText = ""
        var riskLevel = "L0"
        var escalated = false

        body.lines().forEach { line ->
            when {
                line.startsWith("event:") -> {
                    currentEvent = line.removePrefix("event:").trim()
                }
                line.startsWith("data:") -> {
                    val payloadRaw = line.removePrefix("data:").trim()
                    val payload = runCatching { gson.fromJson(payloadRaw, JsonObject::class.java) }.getOrNull()
                    when (currentEvent) {
                        "final_message" -> finalText = payload?.get("text")?.asString.orEmpty()
                        "safety_notice" -> riskLevel = payload?.get("risk_level")?.asString ?: riskLevel
                        "escalation_event" -> escalated = true
                    }
                }
            }
        }

        return ParsedChatResult(
            finalText = finalText.ifBlank { "No response received." },
            riskLevel = riskLevel,
            escalated = escalated
        )
    }
}
