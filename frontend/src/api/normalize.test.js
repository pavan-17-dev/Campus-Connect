import { describe, expect, it } from 'vitest';
import { normalizeConversation, normalizeOrder, normalizeProduct, normalizeUser } from './normalize';

const apiProduct = {
  id: 7,
  title: 'Casio fx-991ES Plus',
  description: 'Exam approved',
  price: '750.00',
  original_price: '1295.00',
  category: 'electronics',
  category_detail: { id: 2, name: 'Electronics', slug: 'electronics' },
  condition: 'like_new',
  condition_display: 'Like New',
  status: 'available',
  is_available: true,
  quantity: 3,
  location: 'CSE Block',
  campus: 'BMS College of Engineering',
  seller: { id: 3, name: 'Priya Nair', avatar: 'PN', college: 'BMS College of Engineering', joined: '2026-01-01', listings: 2 },
  images: [{ id: 1, image: 'http://localhost:8000/media/a.jpg' }],
  is_featured: false,
  is_owner: false,
  created_at: '2026-11-20T10:00:00Z',
};

describe('normalizeProduct', () => {
  it('maps the API product to the shape the components use', () => {
    const p = normalizeProduct(apiProduct);
    expect(p).toMatchObject({
      id: 7,
      name: 'Casio fx-991ES Plus',
      price: 750,
      originalPrice: 1295,
      category: 'electronics',
      condition: 'Like New',
      available: true,
      quantity: 3,
      postedAt: '2026-11-20T10:00:00Z',
      images: ['http://localhost:8000/media/a.jpg'],
    });
    expect(p.seller.name).toBe('Priya Nair');
  });

  it('uses a placeholder image when the listing has no photos', () => {
    const p = normalizeProduct({ ...apiProduct, images: [] });
    expect(p.images[0]).toMatch(/^data:image\/svg\+xml/);
  });
});

describe('normalizeUser / normalizeOrder / normalizeConversation', () => {
  it('converts snake_case fields', () => {
    expect(normalizeUser({ id: 1, full_name: 'A B', student_id: 'X1', is_admin: false, is_email_verified: true, year_of_study: 2 }))
      .toMatchObject({ fullName: 'A B', studentId: 'X1', isAdmin: false, isEmailVerified: true, yearOfStudy: 2 });

    const order = normalizeOrder({ id: 5, product: null, product_title: 'Lamp', quantity: 2, unit_price: '275.00', total_price: '550.00', status: 'pending', can_cancel: true, buyer: {}, seller: {} });
    expect(order).toMatchObject({ id: 5, product: null, productTitle: 'Lamp', quantity: 2, unitPrice: 275, totalPrice: 550, canCancel: true });

    const convo = normalizeConversation({
      id: 9, product: null, unread_count: 2, participant: { id: 3, name: 'Priya' },
      last_message: { id: 1, content: 'Hi', is_mine: false, created_at: '2026-11-20T10:00:00Z' },
    });
    expect(convo.unread).toBe(2);
    expect(convo.messages).toEqual([{ id: 1, from: 'them', text: 'Hi', at: '2026-11-20T10:00:00Z', isRead: undefined }]);
  });
});
