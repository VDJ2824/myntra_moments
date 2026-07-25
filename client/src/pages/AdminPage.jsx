import { useEffect, useState } from 'react';
import { apiClient } from '../api/client';
import ImageWithFallback from '../components/ImageWithFallback';
import StatusView from '../components/StatusView';
import { useToast } from '../components/ToastProvider';

const placeholderImage = {
  url: 'placeholder://product',
  publicId: 'placeholder/product',
  alt: 'Placeholder product image',
  isPrimary: true,
  width: 800,
  height: 1000,
  format: 'png',
  optimizedUrls: {
    thumbnail: 'placeholder://product',
    card: 'placeholder://product',
    hero: 'placeholder://product'
  }
};

const defaultProduct = {
  id: '',
  name: '',
  slug: '',
  brand: '',
  description: '',
  category: 'Apparel',
  subcategory: 'Dresses',
  gender: 'Women',
  originalPrice: 2500,
  discountedPrice: 1999,
  occasions: 'Brunch',
  styles: 'Contemporary',
  formalityLevel: 'Smart Casual',
  patterns: 'Solid',
  materials: 'Cotton Blend',
  colours: 'Coral',
  careInstructions: 'Cold wash',
  tags: 'featured',
  variants: [
    {
      sku: '',
      size: 'M',
      colourName: 'Coral',
      colourFamily: 'Warm',
      stockStatus: 'IN_STOCK'
    }
  ]
};

const defaultSlide = {
  id: '',
  title: '',
  subtitle: '',
  ctaLabel: 'Start a Moment',
  ctaHref: '/moments',
  image: placeholderImage,
  order: 0,
  isActive: true
};

const defaultRule = {
  sourceCity: 'Delhi',
  destinationCity: 'Mumbai',
  estimatedDays: 2,
  shippingCost: 99,
  priority: 1,
  isActive: true
};

function splitCsv(value) {
  return value.split(',').map((item) => item.trim()).filter(Boolean);
}

export default function AdminPage() {
  const { showToast } = useToast();
  const [status, setStatus] = useState({ isLoading: true, error: '' });
  const [products, setProducts] = useState([]);
  const [occasions, setOccasions] = useState([]);
  const [slides, setSlides] = useState([]);
  const [deliveryRules, setDeliveryRules] = useState([]);
  const [productForm, setProductForm] = useState(defaultProduct);
  const [slideForm, setSlideForm] = useState(defaultSlide);
  const [ruleForm, setRuleForm] = useState(defaultRule);
  const [selectedOccasionId, setSelectedOccasionId] = useState('');
  const [occasionDescription, setOccasionDescription] = useState('');
  const [imageUploads, setImageUploads] = useState({ product: null, slide: null, occasion: null });

  useEffect(() => {
    let ignore = false;

    async function loadAdminData() {
      try {
        const [productsResponse, occasionsResponse, slidesResponse, rulesResponse] = await Promise.all([
          apiClient.getAdminProducts(),
          apiClient.getOccasions(),
          apiClient.getHomepageSlides(),
          apiClient.getDeliveryRules()
        ]);
        if (ignore) {
          return;
        }
        setProducts(productsResponse.data.products);
        setOccasions(occasionsResponse.data.occasions);
        setSlides(slidesResponse.data.slides);
        setDeliveryRules(rulesResponse.data.deliveryRules);
        setSelectedOccasionId(occasionsResponse.data.occasions[0]?.id ?? '');
        setOccasionDescription(occasionsResponse.data.occasions[0]?.description ?? '');
        setStatus({ isLoading: false, error: '' });
      } catch (requestError) {
        if (!ignore) {
          setStatus({ isLoading: false, error: requestError.message });
        }
      }
    }

    loadAdminData();

    return () => {
      ignore = true;
    };
  }, []);

  async function handleCreateProduct(event) {
    event.preventDefault();
    try {
      const variants = productForm.variants.map((variant, index) => ({
        ...variant,
        sku: variant.sku || `${productForm.id || 'product'}-sku-${index + 1}`
      }));
      const payload = {
        id: productForm.id,
        name: productForm.name,
        slug: productForm.slug,
        brand: productForm.brand,
        description: productForm.description,
        category: productForm.category,
        subcategory: productForm.subcategory,
        gender: productForm.gender,
        originalPrice: Number(productForm.originalPrice),
        discountedPrice: Number(productForm.discountedPrice),
        occasions: splitCsv(productForm.occasions),
        styles: splitCsv(productForm.styles),
        formalityLevel: productForm.formalityLevel,
        patterns: splitCsv(productForm.patterns),
        materials: splitCsv(productForm.materials),
        colours: splitCsv(productForm.colours),
        careInstructions: splitCsv(productForm.careInstructions),
        tags: splitCsv(productForm.tags),
        variants,
        images: [placeholderImage]
      };
      const response = await apiClient.createAdminProduct(payload);
      let created = response.data.product;
      if (imageUploads.product) {
        const uploadResponse = await apiClient.uploadProductImage(created.id, {
          file: imageUploads.product,
          alt: `${created.name} product image`,
          isPrimary: true
        });
        created = uploadResponse.data.product;
      }
      setProducts((current) => [created, ...current.filter((product) => product.id !== created.id)]);
      setProductForm(defaultProduct);
      setImageUploads((current) => ({ ...current, product: null }));
      showToast('Product created successfully.', 'success');
    } catch (requestError) {
      showToast(requestError.message, 'error');
    }
  }

  async function toggleProduct(product) {
    try {
      const response = await apiClient.updateAdminProduct(product.id, { isActive: !product.isActive });
      setProducts((current) => current.map((item) => (item.id === product.id ? response.data.product : item)));
      showToast('Product updated successfully.', 'success');
    } catch (requestError) {
      showToast(requestError.message, 'error');
    }
  }

  async function saveVariants(product) {
    try {
      const response = await apiClient.replaceProductVariants(product.id, product.variants);
      setProducts((current) => current.map((item) => (item.id === product.id ? response.data.product : item)));
      showToast('Variants updated.', 'success');
    } catch (requestError) {
      showToast(requestError.message, 'error');
    }
  }

  async function saveInventory(product) {
    const firstVariant = product.variants[0];
    if (!firstVariant?.sku) {
      showToast('Create a variant before editing inventory.', 'error');
      return;
    }
    try {
      await apiClient.updateInventory(firstVariant.sku, {
        warehouse: 'Primary Warehouse',
        city: 'Delhi',
        quantity: 12,
        dispatchHours: 24
      });
      showToast('Inventory updated.', 'success');
    } catch (requestError) {
      showToast(requestError.message, 'error');
    }
  }

  async function saveSlide(event) {
    event.preventDefault();
    try {
      let response = await apiClient.saveHomepageSlide({
        ...slideForm,
        order: Number(slideForm.order),
        image: slideForm.image
      });
      let slide = response.data.slide;
      if (imageUploads.slide) {
        response = await apiClient.uploadHomepageSlideImage(slide.id, imageUploads.slide, slide.title);
        slide = response.data.slide;
      }
      setSlides((current) => {
        const next = current.filter((item) => item.id !== slide.id);
        return [...next, slide].sort((a, b) => a.order - b.order);
      });
      setSlideForm(defaultSlide);
      setImageUploads((current) => ({ ...current, slide: null }));
      showToast('Homepage slide saved.', 'success');
    } catch (requestError) {
      showToast(requestError.message, 'error');
    }
  }

  async function saveOccasion(event) {
    event.preventDefault();
    try {
      let response = await apiClient.updateOccasion(selectedOccasionId, { description: occasionDescription });
      let occasion = response.data.occasion;
      if (imageUploads.occasion) {
        response = await apiClient.uploadOccasionImage(selectedOccasionId, imageUploads.occasion, occasion.name);
        occasion = response.data.occasion;
      }
      setOccasions((current) => current.map((item) => (item.id === occasion.id ? occasion : item)));
      showToast('Occasion updated.', 'success');
    } catch (requestError) {
      showToast(requestError.message, 'error');
    }
  }

  async function saveRule(event) {
    event.preventDefault();
    try {
      const response = await apiClient.updateDeliveryRule({
        ...ruleForm,
        estimatedDays: Number(ruleForm.estimatedDays),
        shippingCost: Number(ruleForm.shippingCost),
        priority: Number(ruleForm.priority)
      });
      const savedRule = response.data.deliveryRule;
      setDeliveryRules((current) => {
        const next = current.filter((item) => item.id !== savedRule.id);
        return [...next, savedRule];
      });
      showToast('Delivery rule saved.', 'success');
    } catch (requestError) {
      showToast(requestError.message, 'error');
    }
  }

  if (status.isLoading) {
    return <StatusView title="Loading admin tools" message="Preparing catalogue controls and homepage management." />;
  }

  if (status.error) {
    return <StatusView title="Admin tools unavailable" message={status.error} tone="error" />;
  }

  const activeOccasion = occasions.find((occasion) => occasion.id === selectedOccasionId);

  return (
    <section className="stack admin-page">
      <div className="page-heading">
        <p className="eyebrow">Admin</p>
        <h2>Manage products, occasion styling and homepage content.</h2>
      </div>

      <section className="feature-card admin-section">
        <div className="split-heading">
          <div>
            <p className="eyebrow">Products</p>
            <h3>Create product</h3>
          </div>
        </div>
        <form className="stack" onSubmit={handleCreateProduct}>
          <div className="form-grid three-column">
            {Object.entries(productForm).filter(([key]) => key !== 'variants').map(([key, value]) => (
              <label key={key} className={key === 'description' ? 'field-span-full' : ''}>
                <span>{key}</span>
                <input
                  value={value}
                  onChange={(event) => setProductForm((current) => ({ ...current, [key]: event.target.value }))}
                  required={['id', 'name', 'slug', 'brand', 'description'].includes(key)}
                />
              </label>
            ))}
            <label>
              <span>Primary image</span>
              <input type="file" accept="image/*" onChange={(event) => setImageUploads((current) => ({ ...current, product: event.target.files?.[0] ?? null }))} />
            </label>
          </div>
          <button type="submit" className="primary-button">Create product</button>
        </form>

        <div className="card-grid product-grid">
          {products.map((product) => (
            <article key={product.id} className="feature-card admin-product-card">
              <ImageWithFallback
                src={product.images?.[0]?.optimizedUrls?.card ?? product.images?.[0]?.url ?? product.primaryImage?.url}
                alt={product.name}
                className="product-image"
                placeholderLabel={product.name[0]}
              />
              <div className="card-copy">
                <h3>{product.name}</h3>
                <p>{product.brand}</p>
                <p>{product.isActive ? 'Active' : 'Disabled'}</p>
              </div>
              <div className="inline-actions wrap-actions">
                <button type="button" className="ghost-button compact-button" onClick={() => toggleProduct(product)}>
                  {product.isActive ? 'Disable' : 'Enable'}
                </button>
                <button type="button" className="ghost-button compact-button" onClick={() => saveVariants(product)}>
                  Save variants
                </button>
                <button type="button" className="ghost-button compact-button" onClick={() => saveInventory(product)}>
                  Update inventory
                </button>
              </div>
            </article>
          ))}
        </div>
      </section>

      <section className="feature-card admin-section">
        <p className="eyebrow">Homepage carousel</p>
        <form className="stack" onSubmit={saveSlide}>
          <div className="form-grid three-column">
            {Object.entries(slideForm).filter(([key]) => key !== 'image' && key !== 'isActive').map(([key, value]) => (
              <label key={key}>
                <span>{key}</span>
                <input value={value} onChange={(event) => setSlideForm((current) => ({ ...current, [key]: event.target.value }))} required />
              </label>
            ))}
            <label>
              <span>Slide image</span>
              <input type="file" accept="image/*" onChange={(event) => setImageUploads((current) => ({ ...current, slide: event.target.files?.[0] ?? null }))} />
            </label>
          </div>
          <button type="submit" className="primary-button">Save slide</button>
        </form>
        <div className="card-grid occasion-grid">
          {slides.map((slide) => (
            <article key={slide.id} className="mini-card">
              <ImageWithFallback src={slide.image?.optimizedUrls?.card ?? slide.image?.url} alt={slide.title} className="occasion-image" placeholderLabel={slide.title[0]} />
              <h3>{slide.title}</h3>
              <p>{slide.subtitle}</p>
            </article>
          ))}
        </div>
      </section>

      <section className="feature-card admin-section">
        <p className="eyebrow">Occasion themes</p>
        <form className="stack" onSubmit={saveOccasion}>
          <label>
            <span>Occasion</span>
            <select
              value={selectedOccasionId}
              onChange={(event) => {
                const nextId = event.target.value;
                setSelectedOccasionId(nextId);
                setOccasionDescription(occasions.find((occasion) => occasion.id === nextId)?.description ?? '');
              }}
            >
              {occasions.map((occasion) => (
                <option key={occasion.id} value={occasion.id}>{occasion.name}</option>
              ))}
            </select>
          </label>
          <label>
            <span>Description</span>
            <textarea value={occasionDescription} onChange={(event) => setOccasionDescription(event.target.value)} rows="4" />
          </label>
          <label>
            <span>Occasion image</span>
            <input type="file" accept="image/*" onChange={(event) => setImageUploads((current) => ({ ...current, occasion: event.target.files?.[0] ?? null }))} />
          </label>
          <button type="submit" className="primary-button">Save occasion theme</button>
        </form>
        {activeOccasion ? <p className="subtle-copy">Editing {activeOccasion.name}</p> : null}
      </section>

      <section className="feature-card admin-section">
        <p className="eyebrow">Delivery rules</p>
        <form className="form-grid three-column" onSubmit={saveRule}>
          {Object.entries(ruleForm).map(([key, value]) => (
            <label key={key}>
              <span>{key}</span>
              <input value={value} onChange={(event) => setRuleForm((current) => ({ ...current, [key]: event.target.value }))} />
            </label>
          ))}
          <button type="submit" className="primary-button">Save delivery rule</button>
        </form>
        <div className="card-grid address-grid">
          {deliveryRules.map((rule) => (
            <article key={rule.id} className="mini-card">
              <h3>{rule.sourceCity} to {rule.destinationCity}</h3>
              <p>{rule.estimatedDays} day delivery target</p>
              <p>₹{rule.shippingCost} shipping</p>
            </article>
          ))}
        </div>
      </section>
    </section>
  );
}
