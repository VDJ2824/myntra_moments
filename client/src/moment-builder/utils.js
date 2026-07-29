export const BUILDER_DRAFT_KEY = 'myntra-moment-builder-draft';
export const TODAY_ISO = new Intl.DateTimeFormat('en-CA', {
  timeZone: 'Asia/Kolkata'
}).format(new Date());
export const MIN_BUDGET = 500;
export const MAX_BUDGET = 250000;
export const DEFAULT_REQUESTED_COUNT = 4;
export const NO_PREFERENCE_COLOUR = 'No preference';
export const NO_ACCESSORY_OPTION = 'None';

export const MOMENT_STYLE_OPTIONS = [
  'Comfortable',
  'Elegant',
  'Minimal',
  'Traditional',
  'Trendy',
  'Formal',
  'Relaxed',
  'Glamorous'
];

export const BUDGET_OPTIONS = [
  { id: 'under-2000', label: 'Under ₹2,000', maximumBudget: 2000 },
  { id: '2000-3500', label: '₹2,000–₹3,500', maximumBudget: 3500 },
  { id: '3500-5000', label: '₹3,500–₹5,000', maximumBudget: 5000 },
  { id: '5000-7500', label: '₹5,000–₹7,500', maximumBudget: 7500 },
  { id: '7500-plus', label: '₹7,500+', requiresInput: true },
  { id: 'custom', label: 'Custom budget', requiresInput: true }
];

export const ACCESSORY_LABEL_BY_CANONICAL = {
  footwear: 'Footwear',
  handbag: 'Handbags',
  jewellery: 'Jewellery',
  watch: 'Watches',
  belt: 'Belts',
  tie: 'Ties',
  'laptop-bag': 'Laptop Bags',
  sunglasses: 'Sunglasses',
  scarf: 'Scarves',
  backpack: 'Backpacks',
  'trolley-bag': 'Trolley Bags',
  mojari: 'Mojaris',
  'wedding-loafer': 'Wedding Loafers',
  'groom-brooch': 'Groom Brooches',
  'groom-necklace': 'Groom Necklaces'
};

export const ACCESSORY_CANONICAL_BY_LABEL = {
  Footwear: 'footwear',
  Sandals: 'footwear',
  'Casual Shoes': 'footwear',
  Sneakers: 'footwear',
  Heels: 'footwear',
  Handbag: 'handbag',
  Handbags: 'handbag',
  Purse: 'handbag',
  Purses: 'handbag',
  Jewellery: 'jewellery',
  Chain: 'jewellery',
  Chains: 'jewellery',
  Necklace: 'jewellery',
  Necklaces: 'jewellery',
  Earring: 'jewellery',
  Earrings: 'jewellery',
  Watch: 'watch',
  Watches: 'watch',
  Belt: 'belt',
  Belts: 'belt',
  Tie: 'tie',
  Ties: 'tie',
  'Laptop Bag': 'laptop-bag',
  'Laptop Bags': 'laptop-bag',
  Sunglasses: 'sunglasses',
  Scarf: 'scarf',
  Scarves: 'scarf',
  Backpack: 'backpack',
  Backpacks: 'backpack',
  'Trolley Bag': 'trolley-bag',
  'Trolley Bags': 'trolley-bag',
  Mojari: 'mojari',
  Mojaris: 'mojari',
  'Wedding Loafer': 'wedding-loafer',
  'Wedding Loafers': 'wedding-loafer',
  'Groom Brooch': 'groom-brooch',
  'Groom Brooches': 'groom-brooch',
  'Groom Necklace': 'groom-necklace',
  'Groom Necklaces': 'groom-necklace'
};

export const SIZE_OPTIONS = ['XS', 'S', 'M', 'L', 'XL', 'XXL'];

export const COLOUR_SWATCHES = [
  { name: 'Black', hex: '#19181d' },
  { name: 'White', hex: '#ffffff', textTone: 'dark' },
  { name: 'Navy', hex: '#1f3a72' },
  { name: 'Blue', hex: '#3d7bff' },
  { name: 'Pink', hex: '#ff5ca8' },
  { name: 'Red', hex: '#d63345' },
  { name: 'Green', hex: '#42a76b' },
  { name: 'Yellow', hex: '#ffd95a', textTone: 'dark' },
  { name: 'Beige', hex: '#d8c19b', textTone: 'dark' },
  { name: 'Brown', hex: '#8c5a35' },
  { name: 'Purple', hex: '#7847d7' },
  { name: 'Orange', hex: '#ff914d' },
  { name: 'Pastels', hex: 'linear-gradient(135deg, #ffd0e5, #bfdcff, #fff1d6)', textTone: 'dark' },
  { name: NO_PREFERENCE_COLOUR, hex: 'linear-gradient(135deg, #f7f0ff, #ffe8f0)', textTone: 'dark' }
];

export const DEFAULT_THEME = {
  gradientStart: '#ff4f7a',
  gradientEnd: '#7f56d9',
  accentColour: '#ffe1ee'
};

const COLOUR_FAMILY_SELECTIONS = ['Pastels'];

function validateArrayOfStrings(value) {
  return Array.isArray(value) && value.every((item) => typeof item === 'string');
}

function createResolvedBudget(optionId, currentBudget) {
  const selectedOption = BUDGET_OPTIONS.find((option) => option.id === optionId);
  if (!selectedOption) {
    return '';
  }
  if (selectedOption.requiresInput) {
    return currentBudget ?? '';
  }
  return String(selectedOption.maximumBudget);
}

export function getDefaultWizardState(user = null) {
  return {
    title: '',
    occasionId: '',
    occasionSlug: '',
    occasionName: '',
    requiredDate: '',
    styleKeywords: [],
    budgetOptionId: '',
    maximumBudget: '',
    preferredColours: [],
    avoidedColours: [],
    accessories: [],
    size: user?.preferredSize ?? user?.preferredSizes?.[0] ?? '',
    deliveryAddressId: user?.defaultAddressId ?? '',
    remix: null
  };
}

export function isValidDraftShape(draft) {
  if (!draft || typeof draft !== 'object') {
    return false;
  }

  return (
    typeof draft.title === 'string' &&
    typeof draft.occasionId === 'string' &&
    typeof draft.occasionSlug === 'string' &&
    typeof draft.occasionName === 'string' &&
    typeof draft.requiredDate === 'string' &&
    typeof draft.budgetOptionId === 'string' &&
    typeof draft.maximumBudget === 'string' &&
    typeof draft.size === 'string' &&
    typeof draft.deliveryAddressId === 'string' &&
    (draft.remix === undefined || draft.remix === null || typeof draft.remix === 'object') &&
    validateArrayOfStrings(draft.styleKeywords) &&
    validateArrayOfStrings(draft.preferredColours) &&
    validateArrayOfStrings(draft.avoidedColours) &&
    validateArrayOfStrings(draft.accessories)
  );
}

export function saveDraftToStorage(state) {
  sessionStorage.setItem(BUILDER_DRAFT_KEY, JSON.stringify(state));
}

export function loadDraftFromStorage() {
  const raw = sessionStorage.getItem(BUILDER_DRAFT_KEY);
  if (!raw) {
    return null;
  }

  try {
    const parsed = JSON.parse(raw);
    return isValidDraftShape(parsed) ? parsed : null;
  } catch {
    return null;
  }
}

export function clearDraftFromStorage() {
  sessionStorage.removeItem(BUILDER_DRAFT_KEY);
}

export function toggleListValue(currentValues, value) {
  return currentValues.includes(value)
    ? currentValues.filter((item) => item !== value)
    : [...currentValues, value];
}

export function mergeUnique(values = []) {
  return [...new Set(values.filter(Boolean))];
}

export function canonicalAccessory(accessoryName = '') {
  return ACCESSORY_CANONICAL_BY_LABEL[accessoryName] ?? accessoryName;
}

export function displayAccessory(accessoryName = '') {
  const canonical = canonicalAccessory(accessoryName);
  return ACCESSORY_LABEL_BY_CANONICAL[canonical] ?? accessoryName;
}

export function accessoryOptionsFromOccasion(occasion) {
  const canonicalOptions = mergeUnique(
    (occasion?.suggestedAccessoryTypes ?? []).map((item) => canonicalAccessory(item))
  );

  return [
    ...canonicalOptions.map((value) => ({
      value,
      label: displayAccessory(value)
    })),
    {
      value: NO_ACCESSORY_OPTION,
      label: NO_ACCESSORY_OPTION
    }
  ];
}

export function themeFromOccasion(occasion) {
  if (!occasion) {
    return DEFAULT_THEME;
  }

  return {
    gradientStart: occasion.gradientStart,
    gradientEnd: occasion.gradientEnd,
    accentColour: occasion.accentColour
  };
}

export function selectBudgetOption(optionId, currentBudget = '') {
  return {
    budgetOptionId: optionId,
    maximumBudget: createResolvedBudget(optionId, currentBudget)
  };
}

export function togglePreferredColour(currentValues, colourName) {
  if (colourName === NO_PREFERENCE_COLOUR) {
    return [NO_PREFERENCE_COLOUR];
  }

  const nextValues = currentValues.includes(NO_PREFERENCE_COLOUR)
    ? currentValues.filter((item) => item !== NO_PREFERENCE_COLOUR)
    : [...currentValues];

  return toggleListValue(nextValues, colourName);
}

export function toggleAvoidedColour(currentValues, preferredColours, colourName) {
  if (colourName === NO_PREFERENCE_COLOUR || preferredColours.includes(colourName)) {
    return currentValues;
  }

  return toggleListValue(currentValues, colourName);
}

export function toggleAccessory(currentValues, accessoryName) {
  if (accessoryName === NO_ACCESSORY_OPTION) {
    return [NO_ACCESSORY_OPTION];
  }

  const canonicalName = canonicalAccessory(accessoryName);
  const nextValues = currentValues.includes(NO_ACCESSORY_OPTION)
    ? currentValues.filter((item) => item !== NO_ACCESSORY_OPTION)
    : [...currentValues];

  return toggleListValue(nextValues, canonicalName);
}

export function validateStep(step, wizard, addresses = []) {
  const errors = {};
  const numericBudget = Number(wizard.maximumBudget);
  const selectedBudgetOption = BUDGET_OPTIONS.find((option) => option.id === wizard.budgetOptionId);

  if (step === 1) {
    if (!wizard.occasionId) {
      errors.occasionId = 'Choose one moment to continue.';
    }
    if (!wizard.requiredDate) {
      errors.requiredDate = 'Select a required delivery date.';
    } else if (wizard.requiredDate < TODAY_ISO) {
      errors.requiredDate = 'Required date cannot be in the past.';
    }
  }

  if (step === 2) {
    if (!selectedBudgetOption) {
      errors.maximumBudget = 'Select one total budget option.';
    } else if (selectedBudgetOption.requiresInput) {
      if (!wizard.maximumBudget) {
        errors.maximumBudget = 'Enter the maximum amount you want to spend.';
      } else if (
        Number.isNaN(numericBudget) ||
        numericBudget < MIN_BUDGET ||
        numericBudget > MAX_BUDGET ||
        !Number.isInteger(numericBudget)
      ) {
        errors.maximumBudget = `Budget must be a whole number between ₹${MIN_BUDGET} and ₹${MAX_BUDGET}.`;
      } else if (selectedBudgetOption.id === '7500-plus' && numericBudget < 7501) {
        errors.maximumBudget = 'Enter an amount above ₹7,500 for this budget range.';
      }
    }
  }

  if (step === 3) {
    const preferredWithoutNoPreference = wizard.preferredColours.filter(
      (colour) => colour !== NO_PREFERENCE_COLOUR
    );
    const hasConflict = preferredWithoutNoPreference.some((colour) => wizard.avoidedColours.includes(colour));
    if (hasConflict) {
      errors.preferredColours = 'A colour cannot be both preferred and avoided.';
    }
  }

  if (step === 5) {
    if (!wizard.size) {
      errors.size = 'Select a size to continue.';
    }
    if (!addresses.length) {
      errors.deliveryAddressId = 'Add a saved address in your profile before generating a moment.';
    } else if (!wizard.deliveryAddressId) {
      errors.deliveryAddressId = 'Choose a delivery address.';
    } else if (!addresses.some((address) => address.id === wizard.deliveryAddressId)) {
      errors.deliveryAddressId = 'Choose one of your saved delivery addresses.';
    }
  }

  return errors;
}

export function resolveDeliveryAddressId(wizard, addresses = [], user = null) {
  if (addresses.some((address) => address.id === wizard.deliveryAddressId)) {
    return wizard.deliveryAddressId;
  }

  if (user?.defaultAddressId && addresses.some((address) => address.id === user.defaultAddressId)) {
    return user.defaultAddressId;
  }

  return addresses[0]?.id ?? '';
}

export function buildGeneratePayload(wizard, addresses = [], user = null) {
  const derivedOccasionSlug =
    wizard.occasionSlug || wizard.occasionName?.trim().toLowerCase().replace(/\s+/g, '-');
  const derivedOccasionId =
    wizard.occasionId || (derivedOccasionSlug ? `occasion-${derivedOccasionSlug}` : '');
  const deliveryAddressId = resolveDeliveryAddressId(wizard, addresses, user);
  const preferredColourSelections = wizard.preferredColours.filter(
    (colour) => colour !== NO_PREFERENCE_COLOUR
  );
  const colourFamilies = COLOUR_FAMILY_SELECTIONS.filter((family) =>
    preferredColourSelections.includes(family)
  );
  const preferredColours = preferredColourSelections.filter(
    (colour) => !COLOUR_FAMILY_SELECTIONS.includes(colour)
  );

  return {
    occasionId: derivedOccasionId,
    occasionSlug: derivedOccasionSlug || '',
    occasion: wizard.occasionName || null,
    requiredDate: wizard.requiredDate,
    title: wizard.title || null,
    maximumBudget: Number(wizard.maximumBudget),
    preferredColours,
    avoidedColours: wizard.avoidedColours,
    accessoryCategories: mergeUnique(
      wizard.accessories
        .filter((item) => item !== NO_ACCESSORY_OPTION)
        .map((item) => canonicalAccessory(item))
    ),
    size: wizard.size,
    styleKeywords: mergeUnique(wizard.styleKeywords),
    colourFamilies,
    deliveryAddressId,
    requestedCount: DEFAULT_REQUESTED_COUNT,
    remix: wizard.remix
      ? {
          sourceMomentId: wizard.remix.sourceMomentId,
          sourceCombinationId: wizard.remix.sourceCombinationId,
          preserveOriginal: true,
          itemEdits: wizard.remix.itemEdits.map((item) => ({
            sourceProductId: item.sourceProductId,
            role: item.role,
            action: item.action,
            preferredColours:
              item.preferredColour && item.preferredColour !== NO_PREFERENCE_COLOUR
                ? [item.preferredColour]
                : []
          }))
        }
      : null
  };
}
