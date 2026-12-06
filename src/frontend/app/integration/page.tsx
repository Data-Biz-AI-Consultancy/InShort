import { IntegrationView } from "@/components/integration-view";

/** Browser-reachable Swagger UI. Local compose/dev: :8010; pilot/Caddy: default /docs. */
const DOCS_URL = process.env.NEXT_PUBLIC_DOCS_URL || "/docs";

export default function IntegrationPage() {
  return <IntegrationView docsUrl={DOCS_URL} />;
}
