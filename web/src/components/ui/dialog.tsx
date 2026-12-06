import * as DialogPrimitive from '@radix-ui/react-dialog';
import { X } from 'lucide-react';
import type { ReactNode } from 'react';
import {useContext} from 'react';
import {LanguageContext} from '../../i18n';
import {words} from '../../Workspace';
export function Dialog({open,onOpenChange,title,description,children}:{open:boolean;onOpenChange:(v:boolean)=>void;title:string;description?:string;children:ReactNode}){const lang=useContext(LanguageContext);return <DialogPrimitive.Root open={open} onOpenChange={onOpenChange}><DialogPrimitive.Portal><DialogPrimitive.Overlay className="dialog-overlay"/><DialogPrimitive.Content className="dialog-content" dir={lang==='ar'?'rtl':'ltr'}><DialogPrimitive.Title className="dialog-title">{title}</DialogPrimitive.Title><DialogPrimitive.Description className="muted">{description||words(lang,'عرض الملف وتسجيل المتابعة الإنسانية.','Consulter le dossier et enregistrer le suivi humain.','View the profile and record human follow-up.')}</DialogPrimitive.Description><DialogPrimitive.Close className="dialog-close" aria-label={words(lang,'إغلاق','Fermer','Close')}><X size={20}/></DialogPrimitive.Close>{children}</DialogPrimitive.Content></DialogPrimitive.Portal></DialogPrimitive.Root>}
