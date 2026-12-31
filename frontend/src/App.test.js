import { render, screen } from '@testing-library/react';
import { MemoryRouter } from 'react-router-dom';
import App from './App';
import * as api from './services/apiService';

jest.mock('axios', () => {
  const use = () => {};
  return {
    __esModule: true,
    default: {
      create: () => ({
        interceptors: { request: { use }, response: { use } },
        get: jest.fn(),
        post: jest.fn(),
      }),
    },
  };
});

const show = (path) => {
  render(
    <MemoryRouter initialEntries={[path]}>
      <App />
    </MemoryRouter>
  );
};

beforeEach(() => localStorage.clear());
afterEach(() => jest.restoreAllMocks());

test('without a login every page leads to the sign in page', async () => {
  jest.spyOn(api, 'getAuthStatus').mockResolvedValue({ data: { registration_open: false } });
  show('/messages');
  expect(await screen.findByRole('button', { name: 'Sign in' })).toBeInTheDocument();
  expect(screen.queryByText('Create an account')).toBeNull();
});

test('the first visitor is asked to create the account', async () => {
  jest.spyOn(api, 'getAuthStatus').mockResolvedValue({ data: { registration_open: true } });
  show('/');
  expect(await screen.findByRole('button', { name: 'Create account' })).toBeInTheDocument();
});

test('a saved login is kept, and Telegram is asked for', async () => {
  localStorage.setItem('token', 't');
  jest
    .spyOn(api, 'getCurrentUser')
    .mockResolvedValue({ data: { email: 'ada@example.com', telegram_connected: false } });
  show('/');
  expect(await screen.findByText(/connect your Telegram account/)).toBeInTheDocument();
});
