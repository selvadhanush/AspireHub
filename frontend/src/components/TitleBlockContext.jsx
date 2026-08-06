import { useState } from 'react';
import { TitleBlockContext } from '../context/titleBlockContext';

export function TitleBlockProvider({ children }) {
  const [sessionTitle, setSessionTitle] = useState(null);
  return (
    <TitleBlockContext.Provider value={{ sessionTitle, setSessionTitle }}>{children}</TitleBlockContext.Provider>
  );
}
