// Firebase web app config (Console → Project settings → General → Your apps - Web)
import { initializeApp } from "firebase/app"
import { getDatabase } from "firebase/database"

export const firebaseConfig = {
  
}

export const app = initializeApp(firebaseConfig)
export const db = getDatabase(app)

