package com.onpremassistant.mobile

import android.os.Bundle
import androidx.activity.ComponentActivity
import androidx.activity.compose.setContent
import androidx.activity.enableEdgeToEdge
import androidx.compose.foundation.BorderStroke
import androidx.compose.foundation.border
import androidx.compose.foundation.layout.Arrangement
import androidx.compose.foundation.layout.Box
import androidx.compose.foundation.layout.Column
import androidx.compose.foundation.layout.ColumnScope
import androidx.compose.foundation.layout.Row
import androidx.compose.foundation.layout.Spacer
import androidx.compose.foundation.layout.fillMaxSize
import androidx.compose.foundation.layout.fillMaxWidth
import androidx.compose.foundation.layout.height
import androidx.compose.foundation.layout.padding
import androidx.compose.foundation.layout.widthIn
import androidx.compose.foundation.rememberScrollState
import androidx.compose.foundation.shape.RoundedCornerShape
import androidx.compose.foundation.verticalScroll
import androidx.compose.material3.Button
import androidx.compose.material3.Card
import androidx.compose.material3.CardDefaults
import androidx.compose.material3.CircularProgressIndicator
import androidx.compose.material3.FilledTonalButton
import androidx.compose.material3.MaterialTheme
import androidx.compose.material3.OutlinedButton
import androidx.compose.material3.OutlinedTextField
import androidx.compose.material3.Surface
import androidx.compose.material3.Text
import androidx.compose.runtime.Composable
import androidx.compose.runtime.getValue
import androidx.compose.ui.Alignment
import androidx.compose.ui.Modifier
import androidx.compose.ui.text.font.FontWeight
import androidx.compose.ui.text.style.TextOverflow
import androidx.compose.ui.unit.dp
import androidx.lifecycle.viewmodel.compose.viewModel
import com.onpremassistant.mobile.ui.MentalAssistantViewModel
import com.onpremassistant.mobile.ui.theme.MentalAssistantTheme

class MainActivity : ComponentActivity() {
    override fun onCreate(savedInstanceState: Bundle?) {
        super.onCreate(savedInstanceState)
        enableEdgeToEdge()
        setContent {
            MentalAssistantTheme {
                val vm: MentalAssistantViewModel = viewModel()
                val state by vm.uiState

                Surface(modifier = Modifier.fillMaxSize()) {
                    Box(
                        modifier = Modifier
                            .fillMaxSize()
                            .padding(12.dp)
                            .border(
                                border = BorderStroke(1.dp, MaterialTheme.colorScheme.outlineVariant),
                                shape = RoundedCornerShape(20.dp)
                            )
                            .padding(12.dp)
                    ) {
                        Column(
                            modifier = Modifier
                                .fillMaxSize()
                                .verticalScroll(rememberScrollState()),
                            verticalArrangement = Arrangement.spacedBy(12.dp)
                        ) {
                            HeaderSection(
                                loading = state.isLoading,
                                error = state.error,
                                info = state.info
                            )

                            SectionCard(
                                step = "Step 1",
                                title = "Guardian Setup",
                                subtitle = "Register guardian account to get secure session token"
                            ) {
                                GuardianSection(
                                    email = state.guardianEmail,
                                    phone = state.guardianPhone,
                                    password = state.guardianPassword,
                                    onEmailChange = vm::updateGuardianEmail,
                                    onPhoneChange = vm::updateGuardianPhone,
                                    onPasswordChange = vm::updateGuardianPassword,
                                    onRegister = vm::registerGuardian
                                )
                            }

                            SectionCard(
                                step = "Step 2",
                                title = "Child Profile + Session",
                                subtitle = "Create child profile (age 8-12) and open a chat session"
                            ) {
                                ChildSection(
                                    childName = state.childName,
                                    childAge = state.childAge,
                                    childLanguages = state.childLanguageCsv,
                                    activeLanguage = state.activeLanguage,
                                    onChildNameChange = vm::updateChildName,
                                    onChildAgeChange = vm::updateChildAge,
                                    onChildLanguagesChange = vm::updateChildLanguageCsv,
                                    onActiveLanguageChange = vm::updateActiveLanguage,
                                    onCreateChild = vm::createChildProfile,
                                    onCreateSession = vm::createChatSession,
                                    childId = state.childId,
                                    sessionId = state.sessionId
                                )
                            }

                            SectionCard(
                                step = "Step 3",
                                title = "Chat + Voice",
                                subtitle = "Send messages, simulate push-to-talk, and generate voice reply"
                            ) {
                                ChatSection(
                                    message = state.chatInput,
                                    onMessageChange = vm::updateChatInput,
                                    onSend = vm::sendMessage,
                                    transcriptOverride = state.transcriptOverrideInput,
                                    onTranscriptOverrideChange = vm::updateTranscriptOverride,
                                    onTranscribe = vm::transcribeVoiceStub,
                                    onSynthesize = vm::synthesizeLastAssistantReply,
                                    transcriptId = state.transcriptId,
                                    voiceArtifactUrl = state.voiceArtifactUrl,
                                    riskLevel = state.lastRiskLevel,
                                    escalated = state.lastEscalation,
                                    messages = state.messages
                                )
                            }
                        }
                    }
                }
            }
        }
    }
}

@Composable
private fun HeaderSection(
    loading: Boolean,
    error: String?,
    info: String
) {
    Card(
        modifier = Modifier.fillMaxWidth(),
        shape = RoundedCornerShape(16.dp),
        border = BorderStroke(1.dp, MaterialTheme.colorScheme.outlineVariant),
        colors = CardDefaults.cardColors(
            containerColor = MaterialTheme.colorScheme.primaryContainer.copy(alpha = 0.35f)
        )
    ) {
        Column(
            modifier = Modifier.padding(14.dp),
            verticalArrangement = Arrangement.spacedBy(6.dp)
        ) {
            Text(
                text = "Kid Mental Assistant",
                style = MaterialTheme.typography.headlineSmall,
                fontWeight = FontWeight.Bold
            )
            Text(
                text = "Child-safe, guardian-controlled mental assistant with voice and escalation support.",
                style = MaterialTheme.typography.bodyMedium
            )

            if (loading) {
                Row(
                    modifier = Modifier.fillMaxWidth(),
                    horizontalArrangement = Arrangement.Center
                ) {
                    CircularProgressIndicator()
                }
            }

            error?.let {
                Text(
                    text = "Error: $it",
                    color = MaterialTheme.colorScheme.error,
                    style = MaterialTheme.typography.bodyMedium
                )
            }
            if (info.isNotBlank()) {
                Text(
                    text = info,
                    color = MaterialTheme.colorScheme.primary,
                    style = MaterialTheme.typography.bodyMedium
                )
            }
        }
    }
}

@Composable
private fun SectionCard(
    step: String,
    title: String,
    subtitle: String,
    content: @Composable ColumnScope.() -> Unit
) {
    Card(
        modifier = Modifier.fillMaxWidth(),
        shape = RoundedCornerShape(16.dp),
        border = BorderStroke(1.dp, MaterialTheme.colorScheme.outlineVariant),
        colors = CardDefaults.cardColors(containerColor = MaterialTheme.colorScheme.surface)
    ) {
        Column(
            modifier = Modifier.padding(14.dp),
            verticalArrangement = Arrangement.spacedBy(8.dp)
        ) {
            Text(
                text = step,
                style = MaterialTheme.typography.labelMedium,
                color = MaterialTheme.colorScheme.primary,
                fontWeight = FontWeight.SemiBold
            )
            Text(
                text = title,
                style = MaterialTheme.typography.titleMedium,
                fontWeight = FontWeight.Bold
            )
            Text(
                text = subtitle,
                style = MaterialTheme.typography.bodySmall,
                color = MaterialTheme.colorScheme.onSurfaceVariant
            )
            Spacer(modifier = Modifier.height(4.dp))
            content()
        }
    }
}

@Composable
private fun GuardianSection(
    email: String,
    phone: String,
    password: String,
    onEmailChange: (String) -> Unit,
    onPhoneChange: (String) -> Unit,
    onPasswordChange: (String) -> Unit,
    onRegister: () -> Unit
) {
    Column(verticalArrangement = Arrangement.spacedBy(8.dp)) {
        OutlinedTextField(
            value = email,
            onValueChange = onEmailChange,
            modifier = Modifier.fillMaxWidth(),
            label = { Text("Email") },
            singleLine = true
        )
        OutlinedTextField(
            value = phone,
            onValueChange = onPhoneChange,
            modifier = Modifier.fillMaxWidth(),
            label = { Text("Phone") },
            singleLine = true
        )
        OutlinedTextField(
            value = password,
            onValueChange = onPasswordChange,
            modifier = Modifier.fillMaxWidth(),
            label = { Text("Password") },
            singleLine = true
        )
        Button(
            onClick = onRegister,
            modifier = Modifier.fillMaxWidth()
        ) {
            Text("Register Guardian")
        }
    }
}

@Composable
private fun ChildSection(
    childName: String,
    childAge: String,
    childLanguages: String,
    activeLanguage: String,
    onChildNameChange: (String) -> Unit,
    onChildAgeChange: (String) -> Unit,
    onChildLanguagesChange: (String) -> Unit,
    onActiveLanguageChange: (String) -> Unit,
    onCreateChild: () -> Unit,
    onCreateSession: () -> Unit,
    childId: String,
    sessionId: String
) {
    Column(verticalArrangement = Arrangement.spacedBy(8.dp)) {
        OutlinedTextField(
            value = childName,
            onValueChange = onChildNameChange,
            modifier = Modifier.fillMaxWidth(),
            label = { Text("Child name") },
            singleLine = true
        )
        OutlinedTextField(
            value = childAge,
            onValueChange = onChildAgeChange,
            modifier = Modifier.fillMaxWidth(),
            label = { Text("Age (8-12)") },
            singleLine = true
        )
        OutlinedTextField(
            value = childLanguages,
            onValueChange = onChildLanguagesChange,
            modifier = Modifier.fillMaxWidth(),
            label = { Text("Languages (en,es,hi)") },
            singleLine = true
        )

        Text(
            text = "Active language",
            style = MaterialTheme.typography.labelLarge,
            fontWeight = FontWeight.SemiBold
        )
        Row(
            modifier = Modifier.fillMaxWidth(),
            horizontalArrangement = Arrangement.SpaceEvenly
        ) {
            LanguageButton(language = "en", selected = activeLanguage == "en", onClick = { onActiveLanguageChange("en") })
            LanguageButton(language = "es", selected = activeLanguage == "es", onClick = { onActiveLanguageChange("es") })
            LanguageButton(language = "hi", selected = activeLanguage == "hi", onClick = { onActiveLanguageChange("hi") })
        }

        Column(verticalArrangement = Arrangement.spacedBy(8.dp)) {
            Button(
                onClick = onCreateChild,
                modifier = Modifier.fillMaxWidth()
            ) {
                Text("Create Child")
            }
            FilledTonalButton(
                onClick = onCreateSession,
                modifier = Modifier.fillMaxWidth()
            ) {
                Text("Create Session")
            }
        }

        if (childId.isNotBlank()) {
            InfoTag(label = "Child ID", value = childId)
        }
        if (sessionId.isNotBlank()) {
            InfoTag(label = "Session ID", value = sessionId)
        }
    }
}

@Composable
private fun LanguageButton(
    language: String,
    selected: Boolean,
    onClick: () -> Unit
) {
    if (selected) {
        Button(onClick = onClick, modifier = Modifier.widthIn(min = 72.dp)) {
            Text(language.uppercase())
        }
    } else {
        OutlinedButton(onClick = onClick, modifier = Modifier.widthIn(min = 72.dp)) {
            Text(language.uppercase())
        }
    }
}

@Composable
private fun ChatSection(
    message: String,
    onMessageChange: (String) -> Unit,
    onSend: () -> Unit,
    transcriptOverride: String,
    onTranscriptOverrideChange: (String) -> Unit,
    onTranscribe: () -> Unit,
    onSynthesize: () -> Unit,
    transcriptId: String,
    voiceArtifactUrl: String,
    riskLevel: String,
    escalated: Boolean,
    messages: List<MentalAssistantViewModel.ChatItem>
) {
    Column(verticalArrangement = Arrangement.spacedBy(8.dp)) {
        OutlinedTextField(
            value = transcriptOverride,
            onValueChange = onTranscriptOverrideChange,
            modifier = Modifier.fillMaxWidth(),
            label = { Text("Push-to-talk transcript") },
            minLines = 2,
            maxLines = 4
        )

        Column(verticalArrangement = Arrangement.spacedBy(8.dp)) {
            FilledTonalButton(
                onClick = onTranscribe,
                modifier = Modifier.fillMaxWidth()
            ) {
                Text("Transcribe")
            }
            OutlinedButton(
                onClick = onSynthesize,
                modifier = Modifier.fillMaxWidth()
            ) {
                Text("Voice Reply")
            }
        }

        if (transcriptId.isNotBlank()) {
            InfoTag(label = "Transcript", value = transcriptId)
        }
        if (voiceArtifactUrl.isNotBlank()) {
            InfoTag(label = "Voice URL", value = voiceArtifactUrl)
        }

        OutlinedTextField(
            value = message,
            onValueChange = onMessageChange,
            modifier = Modifier.fillMaxWidth(),
            label = { Text("Message") },
            minLines = 2,
            maxLines = 4
        )
        Button(
            onClick = onSend,
            modifier = Modifier.fillMaxWidth()
        ) {
            Text("Send Message")
        }

        Row(
            modifier = Modifier.fillMaxWidth(),
            horizontalArrangement = Arrangement.spacedBy(8.dp)
        ) {
            StatusPill(label = "Risk: $riskLevel", alert = riskLevel == "L2" || riskLevel == "L3")
            StatusPill(label = if (escalated) "Escalated" else "No Escalation", alert = escalated)
        }

        Surface(
            modifier = Modifier
                .fillMaxWidth()
                .border(BorderStroke(1.dp, MaterialTheme.colorScheme.outlineVariant), RoundedCornerShape(12.dp)),
            shape = RoundedCornerShape(12.dp),
            color = MaterialTheme.colorScheme.surfaceContainerLowest
        ) {
            Column(
                modifier = Modifier.padding(10.dp),
                verticalArrangement = Arrangement.spacedBy(8.dp)
            ) {
                if (messages.isEmpty()) {
                    Text(
                        text = "Conversation appears here after you send a message.",
                        color = MaterialTheme.colorScheme.onSurfaceVariant,
                        style = MaterialTheme.typography.bodySmall
                    )
                } else {
                    messages.takeLast(12).forEach { item ->
                        MessageBubble(item)
                    }
                }
            }
        }
    }
}

@Composable
private fun StatusPill(
    label: String,
    alert: Boolean
) {
    val background = if (alert) {
        MaterialTheme.colorScheme.errorContainer
    } else {
        MaterialTheme.colorScheme.secondaryContainer
    }

    val textColor = if (alert) {
        MaterialTheme.colorScheme.onErrorContainer
    } else {
        MaterialTheme.colorScheme.onSecondaryContainer
    }

    Surface(
        shape = RoundedCornerShape(999.dp),
        color = background,
        border = BorderStroke(1.dp, MaterialTheme.colorScheme.outlineVariant)
    ) {
        Text(
            text = label,
            modifier = Modifier.padding(horizontal = 10.dp, vertical = 6.dp),
            color = textColor,
            style = MaterialTheme.typography.labelMedium,
            maxLines = 1,
            overflow = TextOverflow.Ellipsis
        )
    }
}

@Composable
private fun MessageBubble(item: MentalAssistantViewModel.ChatItem) {
    val isUser = item.author.equals("You", ignoreCase = true)
    val alignment = if (isUser) Alignment.End else Alignment.Start
    val bubbleColor = if (isUser) {
        MaterialTheme.colorScheme.primaryContainer
    } else {
        MaterialTheme.colorScheme.surfaceVariant
    }

    Column(modifier = Modifier.fillMaxWidth()) {
        Surface(
            modifier = Modifier
                .align(alignment)
                .widthIn(max = 320.dp),
            shape = RoundedCornerShape(14.dp),
            color = bubbleColor,
            border = BorderStroke(1.dp, MaterialTheme.colorScheme.outlineVariant)
        ) {
            Column(
                modifier = Modifier.padding(horizontal = 12.dp, vertical = 10.dp),
                verticalArrangement = Arrangement.spacedBy(4.dp)
            ) {
                Text(
                    text = item.author,
                    style = MaterialTheme.typography.labelMedium,
                    color = MaterialTheme.colorScheme.onSurfaceVariant,
                    fontWeight = FontWeight.SemiBold
                )
                Text(
                    text = item.message,
                    style = MaterialTheme.typography.bodyMedium
                )
            }
        }
    }
}

@Composable
private fun InfoTag(
    label: String,
    value: String
) {
    Surface(
        modifier = Modifier.fillMaxWidth(),
        shape = RoundedCornerShape(10.dp),
        color = MaterialTheme.colorScheme.surfaceVariant.copy(alpha = 0.4f),
        border = BorderStroke(1.dp, MaterialTheme.colorScheme.outlineVariant)
    ) {
        Column(modifier = Modifier.padding(10.dp)) {
            Text(
                text = label,
                style = MaterialTheme.typography.labelMedium,
                color = MaterialTheme.colorScheme.onSurfaceVariant
            )
            Text(
                text = value,
                style = MaterialTheme.typography.bodySmall,
                maxLines = 2,
                overflow = TextOverflow.Ellipsis
            )
        }
    }
}
