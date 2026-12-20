
import { useState, useEffect } from 'react'

import {
  BrainCircuit,
  MessageSquare,
  TrendingUp,
  TrendingDown,
  Minus,
  Bell,
  RefreshCw,
  Plus
} from 'lucide-react'

import {
  PieChart,
  Pie,
  Cell,
  ResponsiveContainer,
  Tooltip
} from 'recharts'

import {
  getReviews,
  getNotifications,
  createReview
} from './api'

import './App.css'

const COLORS = {
  positive: '#22c55e',
  negative: '#ef4444',
  neutral: '#f59e0b'
}

const LABELS = {
  positive: 'Positif',
  negative: 'Négatif',
  neutral: 'Neutre'
}

function App() {

  const [reviews, setReviews] = useState([])
  const [notifications, setNotifications] = useState([])
  const [filter, setFilter] = useState('all')
  const [loading, setLoading] = useState(true)
  const [submitting, setSubmitting] = useState(false)
  const [error, setError] = useState('')
  const [success, setSuccess] = useState('')

  const [form, setForm] = useState({
    author: '',
    product: '',
    comment: ''
  })

  async function loadData() {
    try {
      const [reviewData, notificationData] =
        await Promise.all([
          getReviews(),
          getNotifications()
        ])

      setReviews(reviewData)
      setNotifications(notificationData)
      setError('')

    } catch {
      setError('Impossible de contacter les microservices.')
    } finally {
      setLoading(false)
    }
  }

  useEffect(() => {
    loadData()

    const interval = setInterval(loadData, 5000)

    return () => clearInterval(interval)
  }, [])

  const positive = reviews.filter(
    r => r.sentiment === 'positive'
  ).length

  const negative = reviews.filter(
    r => r.sentiment === 'negative'
  ).length

  const neutral = reviews.filter(
    r => r.sentiment === 'neutral'
  ).length

  const chartData = [
    {
      name: 'Positifs',
      value: positive,
      color: COLORS.positive
    },
    {
      name: 'Négatifs',
      value: negative,
      color: COLORS.negative
    },
    {
      name: 'Neutres',
      value: neutral,
      color: COLORS.neutral
    }
  ]

  const filteredReviews = reviews.filter(
    review =>
      filter === 'all' ||
      review.sentiment === filter
  )

  function handleChange(event) {
    setForm(previous => ({
      ...previous,
      [event.target.name]: event.target.value
    }))
  }

  async function handleSubmit(event) {
    event.preventDefault()

    setSubmitting(true)
    setSuccess('')
    setError('')

    try {
      const result = await createReview(form)

      setSuccess(
        `Avis analysé : ${LABELS[result.sentiment]} ` +
        `(${(result.confidence * 100).toFixed(2)} %)`
      )

      setForm({
        author: '',
        product: '',
        comment: ''
      })

      await loadData()

    } catch {
      setError("Impossible d'enregistrer cet avis.")
    } finally {
      setSubmitting(false)
    }
  }

  const stats = [
    {
      title: 'Total des avis',
      value: reviews.length,
      icon: MessageSquare,
      color: '#818cf8'
    },
    {
      title: 'Avis positifs',
      value: positive,
      icon: TrendingUp,
      color: COLORS.positive
    },
    {
      title: 'Avis négatifs',
      value: negative,
      icon: TrendingDown,
      color: COLORS.negative
    },
    {
      title: 'Avis neutres',
      value: neutral,
      icon: Minus,
      color: COLORS.neutral
    }
  ]

  return (

    <div className="app">

      <header className="header">

        <div className="brand">
          <BrainCircuit size={38} />

          <div>
            <h1>ReviewAI</h1>
            <p>Customer Intelligence Platform</p>
          </div>
        </div>

        <div className="header-actions">

          <button onClick={loadData}>
            <RefreshCw size={17} />
            Actualiser
          </button>

          <div className="notification-counter">
            <Bell size={22} />
            <span>{notifications.length}</span>
          </div>

        </div>

      </header>

      <main>

        <section className="page-title">

          <div>
            <p className="eyebrow">
              ANALYTICS DASHBOARD
            </p>

            <h2>Vue d'ensemble</h2>

            <p>
              Analyse intelligente des avis clients
              par Machine Learning.
            </p>
          </div>

          <span className="system-status">
            {loading
              ? 'Chargement...'
              : error
                ? 'Connexion à vérifier'
                : 'API connectées'}
          </span>

        </section>

        {error && (
          <div className="error">{error}</div>
        )}

        {success && (
          <div className="success">{success}</div>
        )}

        <section className="stats-grid">

          {stats.map(stat => {

            const Icon = stat.icon

            return (
              <article
                className="card stat-card"
                key={stat.title}
              >

                <div className="stat-heading">
                  <span>{stat.title}</span>
                  <Icon size={22} color={stat.color} />
                </div>

                <strong style={{ color: stat.color }}>
                  {stat.value}
                </strong>

              </article>
            )
          })}

        </section>

        <section className="dashboard-grid">

          <article className="card">

            <h3>Répartition des sentiments</h3>

            {reviews.length > 0 ? (

              <div className="chart">

                <ResponsiveContainer
                  width="100%"
                  height={260}
                >

                  <PieChart>

                    <Pie
                      data={chartData}
                      dataKey="value"
                      nameKey="name"
                      innerRadius={65}
                      outerRadius={100}
                      paddingAngle={3}
                      stroke="none"
                    >

                      {chartData.map(entry => (
                        <Cell
                          key={entry.name}
                          fill={entry.color}
                        />
                      ))}

                    </Pie>

                    <Tooltip />

                  </PieChart>

                </ResponsiveContainer>

              </div>

            ) : (
              <p className="empty">
                Aucun avis disponible.
              </p>
            )}

            <div className="legend">

              {chartData.map(item => (
                <div key={item.name}>

                  <span
                    className="dot"
                    style={{ background: item.color }}
                  />

                  {item.name} : {item.value}

                </div>
              ))}

            </div>

          </article>

          <article className="card">

            <h3>
              <Plus size={20} />
              Ajouter un avis
            </h3>

            <form onSubmit={handleSubmit}>

              <label htmlFor="author">Nom du client</label>

              <input
                id="author"
                name="author"
                value={form.author}
                onChange={handleChange}
                placeholder="Ex : Jana"
                maxLength={100}
                required
              />

              <label htmlFor="product">Produit</label>

              <input
                id="product"
                name="product"
                value={form.product}
                onChange={handleChange}
                placeholder="Ex : Samsung Galaxy S25"
                maxLength={200}
                required
              />

              <label htmlFor="comment">Commentaire</label>

              <textarea
                id="comment"
                name="comment"
                value={form.comment}
                onChange={handleChange}
                placeholder="Votre expérience..."
                rows={4}
                maxLength={5000}
                required
              />

              <button
                className="primary-button"
                type="submit"
                disabled={submitting}
              >

                <BrainCircuit size={18} />

                {submitting
                  ? 'Analyse en cours...'
                  : "Analyser l'avis"}

              </button>

            </form>

          </article>

        </section>

        <section className="card">

          <div className="section-heading">

            <h3>Historique des avis</h3>

            <select
              aria-label="Filtrer les sentiments"
              value={filter}
              onChange={e => setFilter(e.target.value)}
            >

              <option value="all">
                Tous les sentiments
              </option>

              <option value="positive">Positifs</option>
              <option value="negative">Négatifs</option>
              <option value="neutral">Neutres</option>

            </select>

          </div>

          <div className="table-wrapper">

            <table>

              <thead>
                <tr>
                  <th>Client</th>
                  <th>Produit</th>
                  <th>Commentaire</th>
                  <th>Sentiment</th>
                  <th>Confiance</th>
                </tr>
              </thead>

              <tbody>

                {filteredReviews.map(review => (
                  <tr key={review.id}>

                    <td>{review.author}</td>
                    <td>{review.product}</td>
                    <td>{review.comment}</td>

                    <td>
                      <span
                        className={
                          `sentiment ${review.sentiment}`
                        }
                      >
                        {LABELS[review.sentiment]}
                      </span>
                    </td>

                    <td>
                      {(review.confidence * 100)
                        .toFixed(2)} %
                    </td>

                  </tr>
                ))}

              </tbody>

            </table>

            {filteredReviews.length === 0 && (
              <p className="empty">
                Aucun avis correspondant.
              </p>
            )}

          </div>

        </section>

        <section className="card">

          <h3>
            <Bell size={20} />
            Notifications
          </h3>

          {notifications.length === 0 && (
            <p className="empty">
              Aucune notification.
            </p>
          )}

          {notifications.map(notification => (

            <div
              className="notification"
              key={notification.id}
            >

              <Bell size={20} />

              <div>

                <strong>
                  Avis négatif détecté
                </strong>

                <p>{notification.product}</p>

                <small>
                  Confiance :
                  {' '}
                  {(notification.confidence * 100)
                    .toFixed(2)} %
                </small>

              </div>

            </div>

          ))}

        </section>

      </main>

      <footer>
        ReviewAI - Architecture Microservices
        | REST - gRPC - Redis - PostgreSQL
      </footer>

    </div>

  )
}

export default App
