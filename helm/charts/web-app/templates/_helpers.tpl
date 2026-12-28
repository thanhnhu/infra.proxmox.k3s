{{/* All services of the app: backend, frontend and extraServices, each with every setting filled in */}}
{{- define "web-app.services" -}}
{{- $services := dict "backend" .Values.backend "frontend" .Values.frontend }}
{{- range $name, $app := .Values.extraServices }}
{{- $_ := set $services $name (mergeOverwrite (deepCopy $.Values.extraServiceDefaults) $app) }}
{{- end }}
{{- toYaml $services }}
{{- end }}
