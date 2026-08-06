import { useContext } from 'react';
import { TitleBlockContext } from '../context/titleBlockContext';

export function useSessionTitle() {
  const ctx = useContext(TitleBlockContext);
  if (!ctx) throw new Error('useSessionTitle must be used within a TitleBlockProvider');
  return ctx;
}
