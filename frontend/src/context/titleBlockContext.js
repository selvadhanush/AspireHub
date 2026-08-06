import { createContext } from 'react';

// Lets a page set the session title shown in the sticky TitleBlock header
// without prop-drilling it up through Layout's route tree.
export const TitleBlockContext = createContext(null);
