# NVIDIA model for autonomous Strategy Lab

GitHub repository configuration: Settings → Secrets and variables → Actions

- Repository Secret: NVIDIA_API_KEY (from NVIDIA Build; never put the key in repository files).
- Repository Variable: NVIDIA_API_ENDPOINT = https://integrate.api.nvidia.com/v1
- Repository Variable: NVIDIA_API_MODEL = exact enabled NVIDIA chat-model ID from your NVIDIA API Catalog.

The OpenAI-compatible endpoint is /v1/chat/completions. The authenticated API smoke test must return a valid completion before claiming that a model is available.

Older Quotum cooldowns are not applied to NVIDIA. All research protection remains: 2% risk per trade, 5% daily DD, 10% total DD, immutable training 2023–April 2025, independent validation, untouched holdout. Never execute model-generated code directly. GitHub secret values cannot be read through the current connector.
