/**
 * Terraform Module: Telemetry & Cloud Monitoring Dashboards
 * Provides real-time visibility into Cloud Run request latency (p50/p95/p99),
 * traffic distribution, BigQuery query execution, and active container instances.
 */

resource "google_monitoring_dashboard" "catalog_agent_dashboard" {
  project        = var.project_id
  dashboard_json = jsonencode({
    displayName = "Best Buy Catalog Comparison Agent - Operational Telemetry"
    gridLayout = {
      columns = "2"
      widgets = [
        # Widget 1: Request Latency Percentiles (p50, p95, p99)
        {
          title = "Cloud Run Request Latency (p50 / p95 / p99)"
          xyChart = {
            dataSets = [
              {
                timeSeriesQuery = {
                  timeSeriesFilter = {
                    filter = "metric.type=\"run.googleapis.com/request_latencies\" resource.type=\"cloud_run_revision\" resource.label.\"service_name\"=\"bestbuy-catalog-agent\""
                    aggregation = {
                      alignmentPeriod    = "60s"
                      perSeriesAligner   = "ALIGN_PERCENTILE_95"
                      crossSeriesReducer = "REDUCE_PERCENTILE_95"
                    }
                  }
                }
                plotType   = "LINE"
                legendTemplate = "p95 Latency"
              },
              {
                timeSeriesQuery = {
                  timeSeriesFilter = {
                    filter = "metric.type=\"run.googleapis.com/request_latencies\" resource.type=\"cloud_run_revision\" resource.label.\"service_name\"=\"bestbuy-catalog-agent\""
                    aggregation = {
                      alignmentPeriod    = "60s"
                      perSeriesAligner   = "ALIGN_PERCENTILE_50"
                      crossSeriesReducer = "REDUCE_PERCENTILE_50"
                    }
                  }
                }
                plotType   = "LINE"
                legendTemplate = "p50 Latency"
              }
            ]
          }
        },
        # Widget 2: Request Volume & HTTP Response Codes
        {
          title = "Request Count by HTTP Status Code"
          xyChart = {
            dataSets = [
              {
                timeSeriesQuery = {
                  timeSeriesFilter = {
                    filter = "metric.type=\"run.googleapis.com/request_count\" resource.type=\"cloud_run_revision\" resource.label.\"service_name\"=\"bestbuy-catalog-agent\""
                    aggregation = {
                      alignmentPeriod    = "60s"
                      perSeriesAligner   = "ALIGN_RATE"
                      crossSeriesReducer = "REDUCE_SUM"
                      groupByFields      = ["metric.label.response_code_class"]
                    }
                  }
                }
                plotType   = "STACKED_BAR"
                legendTemplate = "HTTP $${metric.label.response_code_class}xx"
              }
            ]
          }
        },
        # Widget 3: Active Container Instances (Autoscaling)
        {
          title = "Active Container Instances (0-to-N Autoscaling)"
          xyChart = {
            dataSets = [
              {
                timeSeriesQuery = {
                  timeSeriesFilter = {
                    filter = "metric.type=\"run.googleapis.com/container/instance_count\" resource.type=\"cloud_run_revision\" resource.label.\"service_name\"=\"bestbuy-catalog-agent\""
                    aggregation = {
                      alignmentPeriod    = "60s"
                      perSeriesAligner   = "ALIGN_MEAN"
                      crossSeriesReducer = "REDUCE_SUM"
                    }
                  }
                }
                plotType   = "LINE"
                legendTemplate = "Container Instances"
              }
            ]
          }
        },
        # Widget 4: BigQuery Query Execution Rate
        {
          title = "BigQuery Catalog Queries Executed"
          xyChart = {
            dataSets = [
              {
                timeSeriesQuery = {
                  timeSeriesFilter = {
                    filter = "metric.type=\"bigquery.googleapis.com/query/count\" resource.type=\"global\""
                    aggregation = {
                      alignmentPeriod    = "60s"
                      perSeriesAligner   = "ALIGN_RATE"
                      crossSeriesReducer = "REDUCE_SUM"
                    }
                  }
                }
                plotType   = "LINE"
                legendTemplate = "BigQuery Queries / sec"
              }
            ]
          }
        }
      ]
    }
  })
}
