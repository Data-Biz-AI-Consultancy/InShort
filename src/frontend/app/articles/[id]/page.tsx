import { ArticleDetailView } from "@/components/article-detail-view";

type Props = {
  params: Promise<{ id: string }>;
};

export default async function ArticlePage({ params }: Props) {
  const { id } = await params;
  return <ArticleDetailView id={id} />;
}
