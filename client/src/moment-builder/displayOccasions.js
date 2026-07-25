export const DISPLAY_ONLY_OCCASIONS = [
  {
    id: 'display-fest',
    name: 'Fest',
    slug: 'fest',
    description: 'Bright festive looks with movement, colour and polished accents.',
    gradientStart: '#FF7A18',
    gradientEnd: '#AF002D',
    accentColour: '#FFE0C2',
    heroImage: '/images/register/festive-pulse.png',
    suggestedAccessoryTypes: ['Jewellery', 'Scarf'],
    styleKeywords: ['Traditional', 'Trendy', 'Glamorous'],
    displayOnly: true
  },
  {
    id: 'display-interview',
    name: 'Interview',
    slug: 'interview',
    description: 'Confident, clean combinations that stay sharp through the day.',
    gradientStart: '#4B79A1',
    gradientEnd: '#283E51',
    accentColour: '#D9E9F7',
    heroImage: '/images/register/sunset-soiree.png',
    suggestedAccessoryTypes: ['Watch', 'Footwear'],
    styleKeywords: ['Formal', 'Minimal', 'Elegant'],
    displayOnly: true
  },
  {
    id: 'display-vacation',
    name: 'Vacation',
    slug: 'vacation',
    description: 'Easy, breathable styling for travel days, brunches and sunsets.',
    gradientStart: '#FFB347',
    gradientEnd: '#FF6F61',
    accentColour: '#FFF0D9',
    heroImage: '/images/register/weekend-escape.png',
    suggestedAccessoryTypes: ['Sunglasses', 'Footwear'],
    styleKeywords: ['Comfortable', 'Relaxed', 'Trendy'],
    displayOnly: true
  },
  {
    id: 'display-date-night',
    name: 'Date Night',
    slug: 'date-night',
    description: 'Dressed-up evening looks with texture, confidence and glow.',
    gradientStart: '#C31432',
    gradientEnd: '#240B36',
    accentColour: '#F7D5E1',
    heroImage: '/images/register/sunset-soiree.png',
    suggestedAccessoryTypes: ['Handbag', 'Jewellery'],
    styleKeywords: ['Elegant', 'Glamorous', 'Minimal'],
    displayOnly: true
  },
  {
    id: 'display-casual',
    name: 'Casual',
    slug: 'casual',
    description: 'Balanced everyday looks for shopping plans, cafe hops and quick outings.',
    gradientStart: '#FF9966',
    gradientEnd: '#FF5E62',
    accentColour: '#FFE4D8',
    heroImage: '/images/register/weekend-escape.png',
    suggestedAccessoryTypes: ['Footwear', 'Handbag'],
    styleKeywords: ['Comfortable', 'Relaxed', 'Trendy'],
    displayOnly: true
  }
];

export function withDisplayOnlyOccasions(occasions = []) {
  const existingSlugs = new Set(occasions.map((occasion) => occasion.slug));
  return [
    ...occasions,
    ...DISPLAY_ONLY_OCCASIONS.filter((occasion) => !existingSlugs.has(occasion.slug))
  ];
}
