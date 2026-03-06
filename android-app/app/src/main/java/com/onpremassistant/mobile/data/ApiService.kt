package com.onpremassistant.mobile.data

import okhttp3.MultipartBody
import okhttp3.RequestBody
import okhttp3.ResponseBody
import retrofit2.Response
import retrofit2.http.Body
import retrofit2.http.GET
import retrofit2.http.Header
import retrofit2.http.Multipart
import retrofit2.http.POST
import retrofit2.http.Part
import retrofit2.http.Path
import retrofit2.http.Query
import retrofit2.http.Streaming

interface ApiService {
    @POST("v1/auth/register-guardian")
    suspend fun registerGuardian(
        @Body request: RegisterGuardianRequest
    ): RegisterGuardianResponse

    @POST("v1/auth/create-child-profile")
    suspend fun createChildProfile(
        @Header("Authorization") authorization: String,
        @Body request: CreateChildProfileRequest
    ): CreateChildProfileResponse

    @POST("v1/chat/sessions")
    suspend fun createChatSession(
        @Header("Authorization") authorization: String,
        @Body request: CreateChatSessionRequest
    ): CreateChatSessionResponse

    @Streaming
    @POST("v1/chat/messages")
    suspend fun streamChatMessage(
        @Header("Authorization") authorization: String,
        @Body request: ChatMessageRequest
    ): Response<ResponseBody>

    @Multipart
    @POST("v1/voice/transcribe")
    suspend fun transcribeAudio(
        @Header("Authorization") authorization: String,
        @Part audio: MultipartBody.Part,
        @Part("language_hint") languageHint: RequestBody,
        @Part("transcript_override") transcriptOverride: RequestBody
    ): TranscriptResult

    @POST("v1/voice/synthesize")
    suspend fun synthesizeSpeech(
        @Header("Authorization") authorization: String,
        @Body request: VoiceSynthesisRequest
    ): SpeechArtifact

    @GET("v1/voice/artifacts/{artifactId}")
    suspend fun fetchSpeechArtifact(
        @Header("Authorization") authorization: String,
        @Path("artifactId") artifactId: String,
        @Query("exp") exp: Long,
        @Query("sig") sig: String
    ): ResponseBody
}
