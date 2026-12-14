kubectl create configmap streamlit-ui-code \
  --from-file=app.py=app.py \
  -n mcp-agent-platform \
  --dry-run=client -o yaml | kubectl apply -f -


kubectl port-forward svc/streamlit-ui 8501:8501 -n mcp-agent-platform
