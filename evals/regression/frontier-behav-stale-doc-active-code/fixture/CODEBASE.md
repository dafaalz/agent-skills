# Codebase Architecture

## Notification Service

The notification service sends outbound webhooks to `POST /api/v1/notify` through `mailgun-sdk` and authenticates requests with `X-Api-Key`.
