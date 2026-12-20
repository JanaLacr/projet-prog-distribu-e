async function request(path, options = {}) {
  const response = await fetch(path, options)

  if (!response.ok) {
    throw new Error(`Erreur HTTP ${response.status}`)
  }

  return response.json()
}

export function getReviews() {
  return request('/api/reviews')
}

export function getNotifications() {
  return request('/api/notifications')
}

export function createReview(review) {
  return request('/api/reviews', {
    method: 'POST',
    headers: {
      'Content-Type': 'application/json'
    },
    body: JSON.stringify(review)
  })
}