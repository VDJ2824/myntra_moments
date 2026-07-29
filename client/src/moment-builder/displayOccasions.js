export function dedupeOccasions(occasions = []) {
  const seenSlugs = new Set();
  return occasions.filter((occasion) => {
    if (!occasion?.slug || seenSlugs.has(occasion.slug)) {
      return false;
    }
    seenSlugs.add(occasion.slug);
    return true;
  });
}
