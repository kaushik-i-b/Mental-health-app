package com.onpremassistant.mobile.data

import com.google.gson.annotations.SerializedName

data class RegisterGuardianRequest(
    val email: String,
    val phone: String,
    val password: String
)

data class GuardianAccount(
    val id: String,
    val email: String,
    val phone: String
)

data class MfaChallenge(
    @SerializedName("challenge_id") val challengeId: String,
    val channel: String
)

data class RegisterGuardianResponse(
    @SerializedName("guardian_account") val guardianAccount: GuardianAccount,
    @SerializedName("mfa_challenge") val mfaChallenge: MfaChallenge,
    @SerializedName("session_token") val sessionToken: String
)

data class CreateChildProfileRequest(
    @SerializedName("display_name") val displayName: String,
    val age: Int,
    @SerializedName("preferred_languages") val preferredLanguages: List<String>,
    @SerializedName("policy_version") val policyVersion: String = "coppa-hipaa-v1"
)

data class ChildProfile(
    val id: String,
    @SerializedName("guardian_id") val guardianId: String,
    @SerializedName("display_name") val displayName: String,
    val age: Int,
    @SerializedName("preferred_languages") val preferredLanguages: List<String>
)

data class ConsentRecord(
    val id: String,
    @SerializedName("child_id") val childId: String,
    @SerializedName("guardian_id") val guardianId: String,
    @SerializedName("policy_version") val policyVersion: String,
    @SerializedName("signature_hash") val signatureHash: String,
    @SerializedName("granted_at") val grantedAt: String,
    @SerializedName("revoked_at") val revokedAt: String?
)

data class CreateChildProfileResponse(
    @SerializedName("child_profile") val childProfile: ChildProfile,
    @SerializedName("consent_record") val consentRecord: ConsentRecord
)

data class CreateChatSessionRequest(
    @SerializedName("child_id") val childId: String,
    val language: String,
    val mode: String = "kid"
)

data class ChatSession(
    val id: String,
    @SerializedName("child_id") val childId: String,
    val language: String,
    @SerializedName("risk_state") val riskState: String,
    @SerializedName("safety_level") val safetyLevel: String
)

data class CreateChatSessionResponse(
    val session: ChatSession
)

data class ChatMessageRequest(
    @SerializedName("session_id") val sessionId: String,
    val text: String,
    @SerializedName("voice_transcript_id") val voiceTranscriptId: String?
)

data class VoiceSynthesisRequest(
    val text: String,
    val language: String,
    @SerializedName("voice_profile") val voiceProfile: String
)

data class SpeechArtifact(
    val id: String,
    @SerializedName("signed_url") val signedUrl: String,
    @SerializedName("voice_profile") val voiceProfile: String,
    val language: String
)

data class TranscriptResult(
    val id: String,
    val text: String,
    val confidence: Double,
    val language: String
)

data class ParsedChatResult(
    val finalText: String,
    val riskLevel: String,
    val escalated: Boolean
)
