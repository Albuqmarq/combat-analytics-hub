import { useText } from '@/components/language'
import { initials, type Photo } from '@/lib/fighters'
import { cn } from '@/lib/utils'

type Corner = 'red' | 'blue' | 'neutral'

export function FighterAvatar({
  name,
  photo,
  corner = 'neutral',
  className,
}: {
  name: string
  photo?: Photo | null
  corner?: Corner
  className?: string
}) {
  return (
    <div
      aria-hidden="true"
      className={cn(
        'grain relative flex aspect-square items-center justify-center overflow-hidden rounded-md bg-secondary',
        corner === 'red' && 'bg-red-corner/15',
        corner === 'blue' && 'bg-blue-corner/15',
        className,
      )}
    >
      <span
        className={cn(
          'font-display text-[2.5em] font-bold leading-none',
          corner === 'red' && 'text-red-corner',
          corner === 'blue' && 'text-blue-corner',
          corner === 'neutral' && 'text-muted-foreground',
        )}
      >
        {initials(name)}
      </span>
      {photo && (
        // eslint-disable-next-line @next/next/no-img-element
        <img src={photo.src} alt="" className="absolute inset-0 size-full object-cover object-top" />
      )}
      {corner !== 'neutral' && (
        <span
          className={cn(
            'absolute inset-x-0 bottom-0 h-1',
            corner === 'red' ? 'bg-red-corner' : 'bg-blue-corner',
          )}
        />
      )}
    </div>
  )
}

export function PhotoCredit({ photo, className }: { photo: Photo | null; className?: string }) {
  const t = useText()
  if (!photo) return null
  return (
    <p className={cn('text-xs text-muted-foreground', className)}>
      {t.photo}{' '}
      <a href={photo.source} target="_blank" rel="noreferrer" className="underline underline-offset-2 hover:text-foreground">
        {photo.author}
      </a>
      {', '}
      {photo.licenseUrl ? (
        <a href={photo.licenseUrl} target="_blank" rel="noreferrer" className="underline underline-offset-2 hover:text-foreground">
          {photo.license}
        </a>
      ) : (
        photo.license
      )}
    </p>
  )
}
