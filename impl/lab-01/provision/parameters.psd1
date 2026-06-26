@{
    # --- Azure context ---
    Location            = 'eastus'
    ResourceGroup       = 'rg-aiops-labs-ramv2'

    # --- Telemetry resources ---
    LogAnalyticsName    = 'law-aiops-lab01-ramv2'
    AppInsightsName     = 'appi-aiops-lab01-ramv2'

    # --- Azure OpenAI ---
    # OpenAIAccountName must be GLOBALLY unique — change the suffix if provisioning fails on a name clash.
    OpenAIAccountName   = 'oai-aiops-lab01-ramv2'
    OpenAISku           = 'S0'

    # --- Model deployment ---
    # gpt-5.1, model version 2025-11-13 (per lab decision).
    ModelName           = 'gpt-5.1'
    ModelVersion        = '2025-11-13'
    ModelDeploymentName = 'gpt-5.1'
    ModelCapacity       = 20
    ModelSkuName        = 'GlobalStandard'

    # --- Data-plane API version ---
    # DISTINCT from ModelVersion. Confirm a value supported in your subscription/region.
    ApiVersion          = '2025-04-01-preview'
}
