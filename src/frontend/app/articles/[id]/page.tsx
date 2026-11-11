import { ArticleWorkspace } from "@/components/article-workspace";

export default async function ArticlePage({
  params,
}: {
  params: Promise<{ id: string }>;
}) {
  const { id } = await params;
  return <ArticleWorkspace articleId={id} />;
}
