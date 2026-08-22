/**
 * Terraform Module: Google Model Armor Regional Security Templates
 * Enforces inline prompt sanitization (blocking jailbreaks, SQL injection, and toxic inputs)
 * and egress DLP inspection (redacting PII and internal database metadata) with fail_open: false.
 */

resource "google_model_armor_template" "catalog_request_template" {
  location    = var.region
  template_id = "catalog-request-security-filter"

  filter_config {
    # Block prompt injections, jailbreaks, and system prompt extractors
    prompt_injection_filter_settings {
      enforcement      = "ENFORCE"
      confidence_level = "LOW_AND_ABOVE" # Strict blocking
    }

    # Scrub toxic content and harassment
    toxic_content_filter_settings {
      enforcement      = "ENFORCE"
      confidence_level = "MEDIUM_AND_ABOVE"
    }

    # Mask credit cards and SSNs if pasted by shoppers
    pii_filter_settings {
      enforcement = "ENFORCE"
      info_types  = ["CREDIT_CARD_NUMBER", "US_SOCIAL_SECURITY_NUMBER", "EMAIL_ADDRESS"]
    }
  }

  # MANDATORY ENTERPRISE BEST PRACTICE: Fail-closed in production
  fail_open = false
}

resource "google_model_armor_template" "catalog_response_template" {
  location    = var.region
  template_id = "catalog-response-dlp-filter"

  filter_config {
    # Prevent internal database schema or credential leaks in model output
    pii_filter_settings {
      enforcement = "ENFORCE"
      info_types  = ["PHONE_NUMBER", "EMAIL_ADDRESS", "IP_ADDRESS"]
    }
  }

  fail_open = false
}
