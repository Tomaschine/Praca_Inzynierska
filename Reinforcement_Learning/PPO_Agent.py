import torch
import torch.nn as nn
import torch.nn.functional as F
from torch.distributions import Categorical
import numpy as np


class ActorCritic(nn.Module):
    def __init__(self, state_dim, action_dim, num_launchers):
        super().__init__()
        self.action_dim = action_dim
        self.num_launchers = num_launchers

        self.actor = nn.Sequential(
            nn.Linear(state_dim, 256),
            nn.LayerNorm(256),
            nn.ReLU(),
            nn.Linear(256, 256),
            nn.LayerNorm(256),
            nn.ReLU(),
            nn.Linear(256, num_launchers * action_dim)
        )

        self.critic = nn.Sequential(
            nn.Linear(state_dim, 256),
            nn.LayerNorm(256),
            nn.ReLU(),
            nn.Linear(256, 256),
            nn.LayerNorm(256),
            nn.ReLU(),
            nn.Linear(256, 1)
        )

    def get_value(self, state):
        return self.critic(state)

    def get_action_and_value(self, state, valid_mask, action=None):
        logarithms = self.actor(state).view(-1, self.num_launchers, self.action_dim)
        
        logarithms = torch.where(valid_mask, logarithms, torch.tensor(-1e9, device=state.device))
        
        probs = F.softmax(logarithms, dim=-1)
        dist = Categorical(probs)

        if action is None:
            action = dist.sample()

        return action, dist.log_prob(action).sum(dim=-1), dist.entropy().sum(dim=-1), self.critic(state).squeeze(-1)


class RolloutBuffer:
    """On-Policy memory."""
    def __init__(self):
        self.states = []
        self.actions = []
        self.log_probability = []
        self.rewards = []
        self.values = []
        self.dones = []
        self.masks = []

    def clear(self):
        self.states.clear()
        self.actions.clear()
        self.log_probability.clear()
        self.rewards.clear()
        self.values.clear()
        self.dones.clear()
        self.masks.clear()


class PPOAgent:
    def __init__(self, state_dim, action_dim, num_launchers, lr, gamma, gae_lambda,
                 clip_eps, ppo_epochs, batch_size, entropy_coef, value_coef):

        self.device = torch.device("cpu")

        self.num_launchers = num_launchers
        self.action_dim = action_dim
        self.policy = ActorCritic(state_dim, action_dim, num_launchers).to(self.device)
        self.optimizer = torch.optim.Adam(self.policy.parameters(), lr=lr)

        self.buffer = RolloutBuffer()

        self.gamma = gamma
        self.gae_lambda = gae_lambda
        self.clip_eps = clip_eps
        self.ppo_epochs = ppo_epochs
        self.batch_size = batch_size
        self.entropy_coef = entropy_coef
        self.value_coef = value_coef

    def act(self, state, valid_mask):
        state = torch.FloatTensor(state).unsqueeze(0).to(self.device)
        mask = torch.BoolTensor(valid_mask).unsqueeze(0).to(self.device)

        with torch.no_grad():
            action, log_prob, _, value = self.policy.get_action_and_value(state, mask)

        return action.squeeze(0).cpu().numpy(), log_prob.item(), value.item()

    def store(self, state, action, log_prob, reward, value, done, valid_mask):
        self.buffer.states.append(state)
        self.buffer.actions.append(action)
        self.buffer.log_probability.append(log_prob)
        self.buffer.rewards.append(reward)
        self.buffer.values.append(value)
        self.buffer.dones.append(done)
        self.buffer.masks.append(valid_mask)

    def update(self):
        """Actor-Critic update."""
        if len(self.buffer.states) == 0:
            return

        states = torch.FloatTensor(np.array(self.buffer.states)).to(self.device)
        actions = torch.LongTensor(np.array(self.buffer.actions)).to(self.device)
        old_log_probability = torch.FloatTensor(np.array(self.buffer.log_probability)).to(self.device)
        rewards = self.buffer.rewards
        values = self.buffer.values
        dones = self.buffer.dones
        masks = torch.BoolTensor(np.array(self.buffer.masks)).to(self.device)

        advantages = []
        gae = 0
        
        for t in reversed(range(len(rewards))):
            next_value = values[t + 1] if t + 1 < len(rewards) else 0
            done_mask = 1 - float(dones[t])
            delta = rewards[t] + self.gamma * next_value * done_mask - values[t]
            gae = delta + self.gamma * self.gae_lambda * done_mask * gae
            advantages.insert(0, gae)

        advantages = torch.FloatTensor(advantages).to(self.device)
        returns = advantages + torch.FloatTensor(values).to(self.device)

        advantages = (advantages - advantages.mean()) / (advantages.std() + 1e-8)

        dataset_size = len(states)

        for _ in range(self.ppo_epochs):
            indices = np.arange(dataset_size)
            np.random.shuffle(indices)

            for start_idx in range(0, dataset_size, self.batch_size):
                batch_indices = indices[start_idx:start_idx + self.batch_size]

                b_states = states[batch_indices]
                b_actions = actions[batch_indices]
                b_old_log_probability = old_log_probability[batch_indices]
                b_advantages = advantages[batch_indices]
                b_returns = returns[batch_indices]
                b_masks = masks[batch_indices]

                _, new_log_probability, entropy, new_values = self.policy.get_action_and_value(
                    b_states, b_masks, b_actions
                )

                # p_new / p_old
                ratios = torch.exp(new_log_probability - b_old_log_probability)

                # Clipped Surrogate Objective
                surr1 = ratios * b_advantages
                surr2 = torch.clamp(ratios, 1 - self.clip_eps, 1 + self.clip_eps) * b_advantages
                actor_loss = -torch.min(surr1, surr2).mean()

                critic_loss = F.mse_loss(new_values, b_returns)

                loss = actor_loss + self.value_coef * critic_loss - self.entropy_coef * entropy.mean()

                self.optimizer.zero_grad()
                loss.backward()
                torch.nn.utils.clip_grad_norm_(self.policy.parameters(), 1.0)
                self.optimizer.step()

        self.buffer.clear()