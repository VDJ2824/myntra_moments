from app.schemas.taxonomy import ProductTaxonomyMetadata


class TaxonomyService:
    def get_metadata(self) -> ProductTaxonomyMetadata:
        return ProductTaxonomyMetadata()
