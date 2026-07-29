import { useEffect, useMemo, useState } from 'react';
import { apiClient } from '../api/client';
import StatusView from '../components/StatusView';
import { useAuth } from '../context/AuthContext';
import { useToast } from '../components/ToastProvider';

const GENDER_OPTIONS = ['', 'Woman', 'Man', 'Non-binary', 'Prefer not to say'];

const emptyAddress = {
  label: '',
  recipientName: '',
  phone: '',
  addressLine1: '',
  addressLine2: '',
  city: '',
  state: '',
  postalCode: '',
  country: 'India'
};

function AddressForm({ value, onChange, onSubmit, onCancel, isSubmitting, submitLabel }) {
  return (
    <form className="stack" onSubmit={onSubmit}>
      <div className="form-grid two-column">
        {Object.entries({
          label: 'Label',
          recipientName: 'Recipient name',
          phone: 'Phone',
          addressLine1: 'Address line 1',
          addressLine2: 'Address line 2',
          city: 'City',
          state: 'State',
          postalCode: 'Postal code',
          country: 'Country'
        }).map(([field, label]) => (
          <label key={field} className={field === 'addressLine1' || field === 'addressLine2' ? 'field-span' : ''}>
            <span>{label}</span>
            <input
              name={field}
              value={value[field]}
              onChange={(event) => onChange((current) => ({ ...current, [field]: event.target.value }))}
              required={field !== 'addressLine2'}
            />
          </label>
        ))}
      </div>
      <div className="inline-actions">
        <button type="submit" className="primary-button" disabled={isSubmitting}>
          {isSubmitting ? 'Saving...' : submitLabel}
        </button>
        <button type="button" className="ghost-button" onClick={onCancel}>
          Cancel
        </button>
      </div>
    </form>
  );
}

export default function ProfilePage() {
  const { refreshSession } = useAuth();
  const { showToast } = useToast();
  const [profile, setProfile] = useState(null);
  const [status, setStatus] = useState({ isLoading: true, error: '' });
  const [isSavingProfile, setIsSavingProfile] = useState(false);
  const [addressDraft, setAddressDraft] = useState(emptyAddress);
  const [editingAddressId, setEditingAddressId] = useState('');
  const [isSavingAddress, setIsSavingAddress] = useState(false);
  const [form, setForm] = useState({
    name: '',
    email: '',
    phone: '',
    gender: ''
  });

  useEffect(() => {
    let ignore = false;

    async function loadProfile() {
      try {
        const response = await apiClient.getProfile();
        if (ignore) {
          return;
        }
        const user = response.data.user;
        setProfile(user);
        setForm({
          name: user.name,
          email: user.email,
          phone: user.phone,
          gender: user.gender || ''
        });
        setStatus({ isLoading: false, error: '' });
      } catch (requestError) {
        if (!ignore) {
          setStatus({ isLoading: false, error: requestError.message });
        }
      }
    }

    loadProfile();

    return () => {
      ignore = true;
    };
  }, []);

  const addressMap = useMemo(() => profile?.addresses ?? [], [profile]);

  function syncProfile(user) {
    setProfile(user);
    setForm({
      name: user.name,
      email: user.email,
      phone: user.phone,
      gender: user.gender || ''
    });
    refreshSession().catch(() => undefined);
  }

  async function handleProfileSubmit(event) {
    event.preventDefault();
    setIsSavingProfile(true);
    try {
      const response = await apiClient.updateProfile({
        name: form.name,
        email: form.email,
        phone: form.phone,
        gender: form.gender
      });
      syncProfile(response.data.user);
      showToast('Profile saved successfully.', 'success');
    } catch (requestError) {
      showToast(requestError.message, 'error');
    } finally {
      setIsSavingProfile(false);
    }
  }

  function startAddAddress() {
    setEditingAddressId('new');
    setAddressDraft({
      ...emptyAddress,
      recipientName: profile?.name ?? '',
      phone: profile?.phone ?? ''
    });
  }

  function startEditAddress(address) {
    setEditingAddressId(address.id);
    setAddressDraft({ ...emptyAddress, ...address });
  }

  async function handleAddressSubmit(event) {
    event.preventDefault();
    setIsSavingAddress(true);
    try {
      const response = editingAddressId === 'new'
        ? await apiClient.addAddress(addressDraft)
        : await apiClient.updateAddress(editingAddressId, addressDraft);
      syncProfile(response.data.user);
      setEditingAddressId('');
      setAddressDraft(emptyAddress);
      showToast('Address saved successfully.', 'success');
    } catch (requestError) {
      showToast(requestError.message, 'error');
    } finally {
      setIsSavingAddress(false);
    }
  }

  async function handleDeleteAddress(addressId) {
    const isDefault = profile?.defaultAddressId === addressId;
    let replacementAddressId;
    if (isDefault) {
      replacementAddressId = addressMap.find((address) => address.id !== addressId)?.id;
      if (!replacementAddressId) {
        showToast('Add another address before deleting the default one.', 'error');
        return;
      }
    }

    try {
      const response = await apiClient.deleteAddress(addressId, replacementAddressId);
      syncProfile(response.data.user);
      showToast('Address deleted successfully.', 'success');
    } catch (requestError) {
      showToast(requestError.message, 'error');
    }
  }

  async function handleSetDefault(addressId) {
    try {
      const response = await apiClient.setDefaultAddress(addressId);
      syncProfile(response.data.user);
      showToast('Default address updated.', 'success');
    } catch (requestError) {
      showToast(requestError.message, 'error');
    }
  }

  if (status.isLoading) {
    return <StatusView title="Loading profile" message="Fetching the latest account details from the API." />;
  }

  if (status.error) {
    return <StatusView title="Profile unavailable" message={status.error} tone="error" />;
  }

  return (
    <section className="stack">
      <div className="page-heading">
        <p className="eyebrow">Profile</p>
        <h2>Manage your account details and delivery addresses.</h2>
      </div>

      <div className="profile-layout">
        <article className="feature-card">
          <form className="stack" onSubmit={handleProfileSubmit}>
            <div className="form-grid two-column">
              <label>
                <span>Name</span>
                <input value={form.name} onChange={(event) => setForm((current) => ({ ...current, name: event.target.value }))} required />
              </label>
              <label>
                <span>Email</span>
                <input type="email" value={form.email} onChange={(event) => setForm((current) => ({ ...current, email: event.target.value }))} required />
              </label>
              <label>
                <span>Contact number</span>
                <input value={form.phone} onChange={(event) => setForm((current) => ({ ...current, phone: event.target.value }))} required />
              </label>
              <label>
                <span>Gender</span>
                <select value={form.gender} onChange={(event) => setForm((current) => ({ ...current, gender: event.target.value }))}>
                  {GENDER_OPTIONS.map((option) => (
                    <option key={option || 'empty'} value={option}>
                      {option || 'Select gender'}
                    </option>
                  ))}
                </select>
              </label>
            </div>
            <div className="inline-actions">
              <button type="submit" className="primary-button" disabled={isSavingProfile}>
                {isSavingProfile ? 'Saving...' : 'Save profile'}
              </button>
            </div>
          </form>
        </article>

        <aside className="feature-card profile-summary">
          <p className="eyebrow">Default address</p>
          {profile?.defaultAddress ? (
            <>
              <h3>{profile.defaultAddress.label}</h3>
              <p>{profile.defaultAddress.recipientName}</p>
              <p>{profile.defaultAddress.addressLine1}</p>
              {profile.defaultAddress.addressLine2 ? <p>{profile.defaultAddress.addressLine2}</p> : null}
              <p>{profile.defaultAddress.city}, {profile.defaultAddress.state} {profile.defaultAddress.postalCode}</p>
              <p>{profile.defaultAddress.country}</p>
            </>
          ) : (
            <p>No default address selected yet.</p>
          )}
        </aside>
      </div>

      <section className="feature-card">
        <div className="page-heading split-heading">
          <div>
            <p className="eyebrow">Addresses</p>
            <h2>Multiple delivery addresses, with one default.</h2>
          </div>
          <button type="button" className="primary-button" onClick={startAddAddress}>
            Add address
          </button>
        </div>

        {editingAddressId ? (
          <AddressForm
            value={addressDraft}
            onChange={setAddressDraft}
            onSubmit={handleAddressSubmit}
            onCancel={() => {
              setEditingAddressId('');
              setAddressDraft(emptyAddress);
            }}
            isSubmitting={isSavingAddress}
            submitLabel={editingAddressId === 'new' ? 'Add address' : 'Update address'}
          />
        ) : null}

        {addressMap.length ? (
          <div className="card-grid address-grid">
            {addressMap.map((address) => {
              const isDefault = profile?.defaultAddressId === address.id;
              return (
                <article key={address.id} className={`mini-card address-card${isDefault ? ' address-card-default' : ''}`}>
                  <div className="split-heading compact-split">
                    <div>
                      <h3>{address.label}</h3>
                      <p>{address.recipientName}</p>
                    </div>
                    {isDefault ? <span className="status-chip">Default</span> : null}
                  </div>
                  <p>{address.addressLine1}</p>
                  {address.addressLine2 ? <p>{address.addressLine2}</p> : null}
                  <p>{address.city}, {address.state} {address.postalCode}</p>
                  <p>{address.country}</p>
                  <div className="inline-actions">
                    {isDefault ? null : (
                      <button type="button" className="ghost-button compact-button" onClick={() => handleSetDefault(address.id)}>
                        Set default
                      </button>
                    )}
                    <button type="button" className="ghost-button compact-button" onClick={() => startEditAddress(address)}>
                      Edit
                    </button>
                    <button type="button" className="ghost-button compact-button" onClick={() => handleDeleteAddress(address.id)}>
                      Delete
                    </button>
                  </div>
                </article>
              );
            })}
          </div>
        ) : (
          <StatusView title="No addresses yet" message="Add an address to support future moment delivery planning." />
        )}
      </section>
    </section>
  );
}
